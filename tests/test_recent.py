# SPDX-License-Identifier: LGPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 Frank David Martínez Muñoz <mnesarco@gmail.com>
# SPDX-FileNotice: Part of the File Explorer addon.

"""Tests for the recent files grid."""

from __future__ import annotations

import threading
import zipfile
from pathlib import Path

import PySide6.QtCore as qtc
import PySide6.QtGui as qtg
import pytest
from PySide6.QtTest import QTest

from freecad.FileExplorerExt import _recent
from freecad.FileExplorerExt._preferences import add_recent_file, get_recent_files
from freecad.FileExplorerExt._state import State


def _fcstd(path: Path) -> str:
    image = qtg.QImage(64, 64, qtg.QImage.Format.Format_RGB32)
    image.fill(qtg.QColor("red"))
    data = qtc.QByteArray()
    buffer = qtc.QBuffer(data)
    buffer.open(qtc.QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("thumbnails/Thumbnail.png", data.data())
    return str(path)


@pytest.fixture
def grid():
    widget = _recent.RecentFilesWidget(State())
    widget.resize(600, 500)
    yield widget
    widget._executor.shutdown()
    widget.close()


def _wait(condition) -> None:
    for _ in range(300):
        if condition():
            return
        QTest.qWait(10)
    pytest.fail("timed out")


def test_thumbnails_load_outside_the_ui_thread(grid, tmp_path: Path, monkeypatch) -> None:
    path = _fcstd(tmp_path / "part.FCStd")
    add_recent_file(path)
    threads: list[int] = []
    load = _recent.get_fcstd_preview

    def spy(file_path):
        threads.append(threading.get_ident())
        return load(file_path)

    monkeypatch.setattr(_recent, "get_fcstd_preview", spy)
    grid.show()

    assert grid.count() == 1
    _wait(lambda: not grid.item(0).icon().isNull())
    assert threads and threading.get_ident() not in threads


def test_missing_file_is_marked_and_not_opened(grid, tmp_path: Path, monkeypatch) -> None:
    add_recent_file(str(tmp_path / "gone.FCStd"))
    opened: list[str] = []
    monkeypatch.setattr(grid._state, "open_file", opened.append)
    grid.show()

    _wait(lambda: "missing" in grid.item(0).text())
    grid.open_item(grid.item(0))
    assert opened == []


def test_click_and_enter_open_the_file_once(grid, tmp_path: Path, monkeypatch) -> None:
    path = _fcstd(tmp_path / "part.FCStd")
    add_recent_file(path)
    opened: list[str] = []
    monkeypatch.setattr(grid._state, "open_file", opened.append)
    grid.show()

    center = grid.visualItemRect(grid.item(0)).center()
    QTest.mouseClick(grid.viewport(), qtc.Qt.MouseButton.LeftButton, pos=center)
    assert opened == [path]
    QTest.mouseClick(grid.viewport(), qtc.Qt.MouseButton.RightButton, pos=center)
    assert opened == [path]
    QTest.keyClick(grid, qtc.Qt.Key.Key_Return)
    assert opened == [path, path]


def test_burst_of_changes_reloads_once(grid, tmp_path: Path, monkeypatch) -> None:
    path = _fcstd(tmp_path / "part.FCStd")
    add_recent_file(path)
    add_recent_file(str(tmp_path / "other.FCStd"))
    grid.show()
    _wait(lambda: not grid._items[path].icon().isNull())

    reads: list[int] = []
    monkeypatch.setattr(_recent, "get_recent_files", lambda: reads.append(1) or get_recent_files())
    grid.remove_from_list(str(tmp_path / "other.FCStd"))
    for _ in range(10):
        grid.slotParamChanged(None, None, None, None)

    _wait(lambda: grid.count() == 1)
    QTest.qWait(20)
    assert len(reads) == 1
    assert not grid.item(0).icon().isNull()
