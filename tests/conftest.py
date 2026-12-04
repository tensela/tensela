"""What every test shares."""
import os
import tempfile

# The preferences, extensions and cache of the tests, in folders of their own for the whole run, before anything reads
# them: never those of whoever runs them (the command line loads the extensions turned on there).
_HOME = tempfile.mkdtemp(prefix="tensela-tests-")
for _variable, _sub in (("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "share"), ("XDG_CACHE_HOME", "cache")):
    os.environ[_variable] = os.path.join(_HOME, _sub)


def pytest_sessionfinish(session, exitstatus):
    """The windows the tests left open, closed and deleted while Qt is whole. Left for the end, PySide destroys them
    when Python closes, after parts of them (a 3D view) are gone, and the run crashes after every test passed."""
    import sys
    if "PySide6.QtWidgets" not in sys.modules:
        return
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        return
    QApplication.clipboard().clear()
    for widget in QApplication.topLevelWidgets():
        widget.close()
        widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()
