"""Pinned pywebview/Cocoa integration: native navigation and cookie bootstrap."""

from urllib.parse import urlsplit


def install_close_policy(window, runtime):
    from threading import Thread

    import AppKit

    state = {"prompt": None, "stopping": False, "approved": False}

    def stop_then_close():
        runtime.stop_worker()
        state["approved"] = True
        window.destroy()

    def proceed():
        state["stopping"] = True
        runtime.closing = True
        Thread(target=stop_then_close, daemon=True).start()

    def closing():
        if state["approved"]:
            return True
        if state["prompt"] is not None or state["stopping"]:
            return False
        if runtime.closing:
            return True
        if not runtime.busy():
            proceed()
            return False
        # The closing event runs on Cocoa's main thread. pywebview's synchronous
        # confirmation helper waits for that same thread, so use a native sheet.
        alert = AppKit.NSAlert.alloc().init()
        alert.setMessageText_("評測尚未結束")
        alert.setInformativeText_(
            "關閉會停止本應用程式的 worker。已保存成果會保留；執行中狀態不明的任務"
            "將標記中斷，不會自動重送。尚未開始的任務保留，重開 worker 可繼續執行。"
            "取消可繼續等待。"
        )
        alert.addButtonWithTitle_("取消，繼續等待")
        alert.addButtonWithTitle_("停止並關閉")
        state["prompt"] = alert

        def decided(result):
            state["prompt"] = None
            if result == AppKit.NSAlertSecondButtonReturn:
                proceed()

        alert.beginSheetModalForWindow_completionHandler_(window.native, decided)
        return False

    window.events.closing += closing


def install_window_policy(window, runtime):
    # pywebview 6.2.1 has no cancellable navigation event. Keep this OS-specific
    # adapter small and verify it against the pinned native backend during release.
    import AppKit
    import objc
    from Foundation import NSMutableURLRequest
    from webview.platforms.cocoa import BrowserView

    class AIJudgeDownloadDelegate(AppKit.NSObject):
        def download_decideDestinationUsingResponse_suggestedFilename_completionHandler_(
            self, download, response, filename, handler
        ):
            # A sheet keeps WKWebView's event loop alive while choosing a destination.
            panel = AppKit.NSSavePanel.savePanel()
            panel.setNameFieldStringValue_(str(filename))
            panel.setCanCreateDirectories_(True)
            self.panel = panel

            def finished(result):
                handler(panel.URL() if result == AppKit.NSModalResponseOK else None)
                self.panel = None

            panel.beginSheetModalForWindow_completionHandler_(
                BrowserView.instances[window.uid].window, finished
            )

    class AIJudgeNavigationDelegate(BrowserView.BrowserDelegate):
        def webView_navigationAction_didBecomeDownload_(self, view, action, download):
            delegate = AIJudgeDownloadDelegate.alloc().init()
            self.download_delegate = delegate
            download.setDelegate_(delegate)

        def webView_decidePolicyForNavigationAction_decisionHandler_(self, view, action, handler):
            request = action.request()
            url = str(request.URL().absoluteString())
            parsed = urlsplit(url)
            origin = f"{parsed.scheme}://{parsed.netloc}"
            download = action.shouldPerformDownload() and url.startswith(
                "blob:" + runtime.origin + "/"
            )
            if origin != runtime.origin and not download:
                handler(0)
                return
            if (
                parsed.path == "/"
                and request.HTTPMethod() == "GET"
                and (request.valueForHTTPHeaderField_("X-AI-Judge-Bootstrap") != runtime.bootstrap)
            ):
                new = NSMutableURLRequest.requestWithURL_(request.URL())
                new.setValue_forHTTPHeaderField_(runtime.bootstrap, "X-AI-Judge-Bootstrap")
                handler(0)
                view.loadRequest_(new)
                return
            objc.super(
                AIJudgeNavigationDelegate, self
            ).webView_decidePolicyForNavigationAction_decisionHandler_(view, action, handler)

        def webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(
            self, view, config, action, features
        ):
            return None  # Never create an untrusted secondary WebView/browser.

    def attach():
        instance = BrowserView.instances[window.uid]
        delegate = AIJudgeNavigationDelegate.alloc().init()
        instance._browserDelegate = delegate  # Retained for the lifetime of WKWebView.
        instance.webview.setNavigationDelegate_(delegate)
        instance.webview.setUIDelegate_(delegate)

    window.events.before_show += attach
