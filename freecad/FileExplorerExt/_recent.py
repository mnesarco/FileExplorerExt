# SPDX-License-Identifier: LGPL-3.0-or-later
# SPDX-FileCopyrightText: 2025 Frank David Martínez Muñoz <mnesarco@gmail.com>
# SPDX-FileNotice: Part of the File Explorer addon.

"""
FileExplorerExt: Recent Files Grid.
"""

from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from ._files import is_fclist_file, is_fcstd_file, show_in_folder
from ._intl import tr
from ._preferences import (
    get_recent_files,
    get_recent_files_group,
    remove_recent_file,
)
from ._preview import get_fcstd_preview
from ._qt import QtCompat, qtc, qtg, qtw
from ._state import State
from ._style import Icons

_CARD_WIDTH = 150
_CARD_HEIGHT = 210
_CARD_SPACING = 10
_ICON_SIZE = 142


class _CardDelegate(qtw.QStyledItemDelegate):
    """
    Paints every item with one shared hidden button, so cards follow the theme.
    """

    def __init__(self, parent: qtw.QWidget) -> None:
        super().__init__(parent)
        button = qtw.QToolButton(parent)
        button.hide()
        button.setToolButtonStyle(QtCompat.ToolButtonStyle.ToolButtonTextUnderIcon)
        button.setIconSize(qtc.QSize(_ICON_SIZE, _ICON_SIZE))
        button.setStyleSheet("QToolButton { padding: 10px 6px; border: 0px; }")
        self._button = button

    def paint(self, painter: qtg.QPainter, option, index) -> None:
        button = self._button
        button.setText(index.data())
        button.setIcon(index.data(QtCompat.ItemDataRole.DecorationRole) or qtg.QIcon())
        card = qtw.QStyleOptionToolButton()
        button.initStyleOption(card)
        card.rect = option.rect
        # Themes rarely style a focused tool button: show the keyboard position as hover.
        hover = QtCompat.StyleState.State_MouseOver
        if option.state & (hover | QtCompat.StyleState.State_HasFocus):
            card.state |= hover
        painter.save()
        button.style().drawComplexControl(
            QtCompat.ComplexControl.CC_ToolButton, card, painter, button
        )
        painter.restore()


class RecentFilesWidget(qtw.QListWidget):
    """
    Grid of recent files with thumbnails.
    """

    _state: State
    _file_checked: qtc.Signal = qtc.Signal(str, bool, object)

    def __init__(
        self,
        state: State,
        parent: qtw.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("FileExplorerExt_Recent")
        self._state = state
        self._dirty = True
        self._items: dict[str, qtw.QListWidgetItem] = {}
        self._jobs: list[Future] = []
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._file_checked.connect(self._on_file_checked)
        # One file operation rewrites many MRU entries: reload once per burst, and
        # never from inside the click handler of the item being reloaded.
        self._reload_timer = qtc.QTimer(self)
        self._reload_timer.setSingleShot(True)
        self._reload_timer.timeout.connect(self._load_recent_files)
        self._init_ui()
        state.request_recent_files.connect(self._load_recent_files)
        state.recent_files_changed.connect(self._mark_dirty)

        self.pref_group = get_recent_files_group()
        self.pref_group.AttachManager(self)

    def _init_ui(self) -> None:
        self.setViewMode(QtCompat.ListView_ViewMode.IconMode)
        self.setFlow(QtCompat.ListView_Flow.LeftToRight)
        self.setResizeMode(QtCompat.ListView_ResizeMode.Adjust)
        self.setMovement(QtCompat.ListView_Movement.Static)
        self.setWrapping(True)
        self.setSpacing(_CARD_SPACING)
        self.setUniformItemSizes(True)
        self.setItemDelegate(_CardDelegate(self))
        self.viewport().setAttribute(QtCompat.WidgetAttribute.WA_Hover)
        self.setGridSize(qtc.QSize(_CARD_WIDTH + _CARD_SPACING, _CARD_HEIGHT + _CARD_SPACING))
        self.setContextMenuPolicy(QtCompat.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.on_context_menu)
        self.itemClicked.connect(self.open_item)

    def _add_item(self, path: str, icon: qtg.QIcon | None) -> qtw.QListWidgetItem:
        item = qtw.QListWidgetItem(Path(path).stem, self)
        item.setSizeHint(qtc.QSize(_CARD_WIDTH, _CARD_HEIGHT))
        item.setData(QtCompat.ItemDataRole.UserRole, path)
        item.setToolTip(path)
        if is_fclist_file(path):
            item.setIcon(Icons.FCList)
        elif icon is not None:
            item.setIcon(icon)
        return item

    def _mark_dirty(self) -> None:
        """Rebuild lazily: a batch of file operations must not reload every thumbnail."""
        self._dirty = True
        if self.isVisible():
            self._reload_timer.start(0)

    def _load_recent_files(self) -> None:
        self._dirty = False
        self._reload_timer.stop()
        for job in self._jobs:
            job.cancel()
        # Keep the current thumbnails until the worker refreshes them, to avoid flicker.
        icons = {path: item.icon() for path, item in self._items.items()}
        self.clear()
        self._items = {
            path: self._add_item(path, icons.get(path)) for path in get_recent_files() if path
        }
        self._jobs = [self._executor.submit(self._check_file, path) for path in self._items]

    def _check_file(self, path: str) -> None:
        """Worker thread: disk access only, no widgets and no QPixmap."""
        exists = Path(path).exists()
        image = get_fcstd_preview(path) if exists and is_fcstd_file(path) else None
        self._file_checked.emit(path, exists, image)

    def _on_file_checked(self, path: str, exists: bool, image: qtg.QImage | None) -> None:
        item = self._items.get(path)
        if item is None:
            return
        if not exists:
            missing = tr("FileExplorerExt", "missing")
            item.setText(f"{Path(path).stem} ({missing})")
            item.setToolTip(tr("FileExplorerExt", "Missing: {}").format(path))
        elif image is not None and not image.isNull():
            item.setIcon(qtg.QIcon(qtg.QPixmap.fromImage(image)))

    def open_item(self, item: qtw.QListWidgetItem) -> None:
        path = item.data(QtCompat.ItemDataRole.UserRole)
        if Path(path).exists():
            self._state.open_file(path)

    def keyPressEvent(self, event: qtg.QKeyEvent) -> None:
        # 'itemActivated' is not connected: it can fire on top of a click.
        item = self.currentItem()
        if item and event.key() in (QtCompat.Key_Return, QtCompat.Key_Enter):
            event.accept()
            self.open_item(item)
            return
        super().keyPressEvent(event)

    def on_context_menu(self, position: qtc.QPoint) -> None:
        item = self.itemAt(position)
        if item is None:
            return
        # The list can be reloaded while the menu is open: keep the path, not the item.
        path = item.data(QtCompat.ItemDataRole.UserRole)
        menu = qtw.QMenu(self)
        if Path(path).exists():
            QtCompat.addAction(
                menu,
                Icons.SysOpen,
                tr("FileExplorerExt", "Open"),
                lambda: self._state.open_file(path),
            )
            QtCompat.addAction(
                menu,
                Icons.SysOpen,
                tr("FileExplorerExt", "Show containing folder"),
                lambda: show_in_folder(path),
            )
            menu.addSeparator()
        QtCompat.addAction(
            menu,
            Icons.Trash,
            tr("FileExplorerExt", "Remove from list"),
            lambda: self.remove_from_list(path),
        )
        QtCompat.exec_menu(menu, self.viewport().mapToGlobal(position))

    def remove_from_list(self, path: str) -> None:
        remove_recent_file(path)
        self._mark_dirty()

    def showEvent(self, event: qtg.QShowEvent) -> None:
        if self._dirty:
            self._load_recent_files()
        super().showEvent(event)

    def slotParamChanged(self, _grp, _typ, _entry, _value) -> None:
        self._mark_dirty()
