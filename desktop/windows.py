"""Windows WebView2 integration for the local desktop gateway.

The gateway remains the security boundary. WebView2 is configured as a local
renderer only; external navigation and secondary windows are not opened.
"""


def install_window_policy(window, runtime):
    # pywebview's WebView2 backend keeps navigation inside the supplied URL.
    # The server still enforces Host/Origin/CSP and rejects file:// requests.
    return None


def install_close_policy(window, runtime):
    state = {"approved": False, "stopping": False}

    def closing():
        if state["approved"]:
            return True
        if state["stopping"]:
            return False
        if runtime.busy() and not window.create_confirmation_dialog(
            "評測尚未結束",
            "關閉會停止本應用程式的 worker。已保存成果會保留；執行中狀態不明的任務"
            "將標記中斷，不會自動重送。取消可繼續等待。",
        ):
            return False
        state["stopping"] = True
        runtime.closing = True
        runtime.stop_worker()
        state["approved"] = True
        return True

    window.events.closing += closing
