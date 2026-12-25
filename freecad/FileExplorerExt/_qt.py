# SPDX-License-Identifier: LGPL-3.0-or-later
# SPDX-FileCopyrightText: 2025 Frank David Martínez Muñoz <mnesarco@gmail.com>
# SPDX-FileNotice: Part of the File Explorer addon.

"""
FileExplorerExt: Qt
"""

from collections.abc import Callable

from typing import TYPE_CHECKING

if not TYPE_CHECKING:
    import PySide.QtCore as qtc
    import PySide.QtGui as qtg

    try:
        import PySide.QtWidgets as qtw
    except ImportError:
        qtw = qtg

    try:
        IS_QT6_SUPPORTED = qtc.qVersion().startswith("6.")
    except Exception:
        IS_QT6_SUPPORTED = False

if TYPE_CHECKING:
    import PySide6.QtCore as qtc
    import PySide6.QtGui as qtg
    import PySide6.QtWidgets as qtw

    IS_QT6_SUPPORTED = True


if not IS_QT6_SUPPORTED:

    class QtCompat:
        """Compatibility layer for Qt5 enum differences."""

        Version = 5

        ItemFlag = qtc.Qt
        DropAction = qtc.Qt
        DragDropMode = qtw.QAbstractItemView
        SelectionMode = qtw.QAbstractItemView
        ContextMenuPolicy = qtc.Qt
        SelectionFlag = qtc.QItemSelectionModel
        EchoMode = qtw.QLineEdit
        AlignmentFlag = qtc.Qt
        AspectRatioMode = qtc.Qt
        TransformationMode = qtc.Qt
        Orientation = qtc.Qt.Orientation
        ToolButtonStyle = qtc.Qt
        FocusPolicy = qtc.Qt
        PatternOption = qtc.QRegularExpression
        StandardButton = qtw.QMessageBox
        ItemDataRole = qtc.Qt
        SizePolicy = qtw.QSizePolicy
        EditTrigger = qtw.QAbstractItemView
        ShortcutContext = qtc.Qt
        PaletteColorRole = qtg.QPalette
        ScrollBarPolicy = qtc.Qt
        TextElideMode = qtc.Qt
        WidgetAttribute = qtc.Qt
        MessageBoxIcon = qtw.QMessageBox
        Key_Return = qtc.Qt.Key_Return
        Key_Enter = qtc.Qt.Key_Enter

        ListView_ViewMode = qtw.QListView
        ListView_Flow = qtw.QListView
        ListView_ResizeMode = qtw.QListView
        ListView_Movement = qtw.QListView

        SortOrder = qtc.Qt
        StyleState = qtw.QStyle
        ComplexControl = qtw.QStyle

        class DockWidgetArea:
            names = {
                qtc.Qt.NoDockWidgetArea: "NoDockWidgetArea",
                qtc.Qt.LeftDockWidgetArea: "LeftDockWidgetArea",
                qtc.Qt.RightDockWidgetArea: "RightDockWidgetArea",
                qtc.Qt.TopDockWidgetArea: "TopDockWidgetArea",
                qtc.Qt.BottomDockWidgetArea: "BottomDockWidgetArea",
                qtc.Qt.AllDockWidgetAreas: "AllDockWidgetAreas",
                qtc.Qt.DockWidgetArea_Mask: "DockWidgetArea_Mask",
            }

        for _key, _val in DockWidgetArea.names.items():
            setattr(DockWidgetArea, _val, _key)

        @staticmethod
        def dock_area_name(value):
            return QtCompat.DockWidgetArea.names.get(
                value,
                "LeftDockWidgetArea",
            )

        @staticmethod
        def get_event_pos(event):
            return event.pos()

        @staticmethod
        def exec_menu(menu, pos):
            return menu.exec_(pos)

        @staticmethod
        def set_file_system_options(model):
            pass

        @staticmethod
        def addAction(
            widget: qtw.QWidget,
            icon: qtg.QIcon | None = None,
            text: str | None = None,
            call: Callable | None = None,
        ) -> qtg.QAction:
            action = qtg.QAction(widget)
            if text:
                action.setText(text)
            if icon:
                action.setIcon(icon)
            if call:
                action.triggered.connect(call)
            if isinstance(widget, qtw.QToolBar):
                btn = qtw.QToolButton(widget)
                btn.setDefaultAction(action)
                widget.addWidget(btn)
            else:
                widget.addAction(action)
            return action

        @staticmethod
        def get_text(parent, title, label):
            return qtw.QInputDialog.getText(parent, title, label)

        @staticmethod
        def message_box(parent, title, text):
            qtw.QMessageBox.warning(parent, title, text)


if IS_QT6_SUPPORTED:

    class QtCompat:
        """Compatibility layer for Qt6 enum differences."""

        Version = 6

        ItemFlag = qtc.Qt.ItemFlag
        DropAction = qtc.Qt.DropAction
        DragDropMode = qtw.QAbstractItemView.DragDropMode
        SelectionMode = qtw.QAbstractItemView.SelectionMode
        ContextMenuPolicy = qtc.Qt.ContextMenuPolicy
        SelectionFlag = qtc.QItemSelectionModel.SelectionFlag
        EchoMode = qtw.QLineEdit.EchoMode
        AlignmentFlag = qtc.Qt.AlignmentFlag
        AspectRatioMode = qtc.Qt.AspectRatioMode
        TransformationMode = qtc.Qt.TransformationMode
        Orientation = qtc.Qt.Orientation
        ToolButtonStyle = qtc.Qt.ToolButtonStyle
        FocusPolicy = qtc.Qt.FocusPolicy
        DockWidgetArea = qtc.Qt.DockWidgetArea
        PatternOption = qtc.QRegularExpression.PatternOption
        StandardButton = qtw.QMessageBox.StandardButton
        ItemDataRole = qtc.Qt.ItemDataRole
        SizePolicy = qtw.QSizePolicy.Policy
        EditTrigger = qtw.QAbstractItemView.EditTrigger
        ShortcutContext = qtc.Qt.ShortcutContext
        PaletteColorRole = qtg.QPalette.ColorRole
        ScrollBarPolicy = qtc.Qt.ScrollBarPolicy
        TextElideMode = qtc.Qt.TextElideMode
        WidgetAttribute = qtc.Qt.WidgetAttribute
        MessageBoxIcon = qtw.QMessageBox.Icon
        Key_Return = qtc.Qt.Key.Key_Return
        Key_Enter = qtc.Qt.Key.Key_Enter

        ListView_ViewMode = qtw.QListView.ViewMode
        ListView_Flow = qtw.QListView.Flow
        ListView_ResizeMode = qtw.QListView.ResizeMode
        ListView_Movement = qtw.QListView.Movement

        SortOrder = qtc.Qt.SortOrder
        StyleState = qtw.QStyle.StateFlag
        ComplexControl = qtw.QStyle.ComplexControl

        @staticmethod
        def get_event_pos(event: qtg.QMouseEvent | qtg.QDropEvent):
            """Get position from mouse event."""
            return event.position().toPoint()

        @staticmethod
        def exec_menu(menu: qtw.QMenu, pos: qtc.QPoint):
            """Execute menu."""
            return menu.exec(pos)  # type: ignore

        @staticmethod
        def set_file_system_options(model: qtw.QFileSystemModel):
            """Set QFileSystemModel options."""
            model.setOptions(qtw.QFileSystemModel.Option.DontUseCustomDirectoryIcons)

        @staticmethod
        def addAction(
            widget: qtw.QWidget,
            icon: qtg.QIcon | None = None,
            text: str | None = None,
            call: Callable | None = None,
        ) -> qtg.QAction:
            return widget.addAction(icon or qtg.QIcon(), text or "", call)

        @staticmethod
        def get_text(parent, title, label):
            return qtw.QInputDialog.getText(parent, title, label)

        @staticmethod
        def message_box(parent, title, text):
            qtw.QMessageBox.warning(parent, title, text)

        @staticmethod
        def dock_area_name(value: qtc.Qt.DockWidgetArea):
            return (
                value.name if value is not None else qtc.Qt.DockWidgetArea.LeftDockWidgetArea.name
            )
