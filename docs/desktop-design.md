# ReelChisel desktop visual direction

Use the site graphite (#101214), raised panels (#1c2126), off-white text and lime (#d6ff54) for primary actions, focus, the drop target and playhead. Reserve red for destructive actions. Keep labels on unfamiliar tools. Preserve keyboard order, focus hints and compact wrapping.

[Lucide](https://lucide.dev/guide/) provides consistent outline geometry for editing actions. The distributed masks include the upstream licence in guide/icons. To refresh, install lucide-static@1.88.0 under dist/art with npm, then run render_icons.py with Pillow, Playwright and Chrome. The installed editor uses local masks scaled to each control. No font installation or network is required.

[Fluent System Icons](https://github.com/microsoft/fluentui-system-icons) also offers filled variants. Keep a single family for consistency. [CustomTkinter](https://customtkinter.tomschimansky.com/documentation/scaling/) provides scaled widgets and [Qt for Python](https://doc.qt.io/qtforpython-6/) offers a broader desktop toolkit. Retaining Tk preserves the existing timeline, shortcuts, drag-and-drop and automation tests while we improve individual surfaces.

Follow through on secondary windows, zoom controls, accessible focus, scrollbars and dark form fields. Check high DPI, compact layouts, disabled state contrast and guide imagery before release.
