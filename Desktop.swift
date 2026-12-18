import AppKit
import WebKit
import UserNotifications

final class Desktop: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate, NSWindowDelegate, WKScriptMessageHandler, UNUserNotificationCenterDelegate {
    var statusItem: NSStatusItem?
    let keepKey = "KeepRSSRunning"
    var keepRunning: Bool { UserDefaults.standard.bool(forKey: keepKey) }

    @objc func reopen() {
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    @objc func toggleBackground(_ sender: NSMenuItem) {
        UserDefaults.standard.set(!keepRunning, forKey: keepKey)
        sender.state = keepRunning ? .on : .off
        if !keepRunning { reopen() }
        updateStatusItem()
    }

    func updateStatusItem() {
        if let item = statusItem { NSStatusBar.system.removeStatusItem(item); statusItem = nil }
        guard keepRunning else { return }
        let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        item.button?.title = "✦"
        item.button?.toolTip = "KiDashly"
        let menu = NSMenu()
        menu.addItem(withTitle: "Afficher KiDashly", action: #selector(reopen), keyEquivalent: "").target = self
        menu.addItem(withTitle: "Quitter KiDashly", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        item.menu = menu
        statusItem = item
    }

    func windowShouldClose(_ sender: NSWindow) -> Bool {
        if keepRunning { sender.orderOut(nil); return false }
        return true
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        reopen(); return true
    }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame,
              message.frameInfo.request.url?.absoluteString.hasPrefix(base + "/") == true,
              let data = message.body as? [String: Any] else { return }
        if let filename = data["file"] as? String, ["KiDashly.opml","article.md"].contains(filename),
           let text = data["text"] as? String {
            let panel = NSSavePanel()
            panel.nameFieldStringValue = filename
            panel.beginSheetModal(for: window) { answer in
                guard answer == .OK, let url = panel.url else { return }
                do { try text.write(to: url, atomically: true, encoding: .utf8) }
                catch { NSAlert(error: error).runModal() }
            }
            return
        }
        let center = UNUserNotificationCenter.current()
        if data["authorize"] as? Bool == true {
            center.requestAuthorization(options: [.alert,.sound]) { ok, _ in
                if !ok { DispatchQueue.main.async {
                    _ = self.prompt("Notifications refusées. Vérifie les réglages macOS de KiDashly.", confirm: false)
                }}
            }
            return
        }
        guard let id = data["id"] as? Int, let path = web.url?.path else { return }
        let content = UNMutableNotificationContent()
        content.title = data["title"] as? String ?? "KiDashly"
        content.body = data["text"] as? String ?? ""
        content.userInfo = ["article": id, "path": path]
        center.add(UNNotificationRequest(identifier: UUID().uuidString, content: content, trigger: nil))
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
        withCompletionHandler completion: @escaping (UNNotificationPresentationOptions) -> Void) {
        completion([.banner,.list])
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
        withCompletionHandler completion: @escaping () -> Void) {
        let data = response.notification.request.content.userInfo
        DispatchQueue.main.async {
            defer { completion() }
            guard let id = data["article"] as? Int, let path = data["path"] as? String else { return }
            if self.web.url?.path == path {
                self.reopen()
                self.web.evaluateJavaScript("RSS.open(\(id))")
            } else if let url = URL(string: self.base + path.trimmingCharacters(in: CharacterSet(charactersIn: "/")).split(separator: "/").map { "/"+String($0) }.joined() + "/live#rss-\(id)") {
                NSWorkspace.shared.open(url)
            }
        }
    }
    let server = Process()
    let output = Pipe()
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1150, height: 760),
                          styleMask: [.titled, .closable, .resizable, .miniaturizable], backing: .buffered, defer: false)
    let web = WKWebView()
    let base = "http://127.0.0.1:8767"
    var ready = false
    var closing = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        let menu = NSMenu()
        let main = NSMenu(title: "KiDashly")
        menu.addItem(withTitle: "KiDashly", action: nil, keyEquivalent: "").submenu = main
        let keep = main.addItem(withTitle: "Rester actif à la fermeture de la fenêtre", action: #selector(toggleBackground(_:)), keyEquivalent: "")
        keep.target = self
        keep.state = keepRunning ? .on : .off
        window.delegate = self
        updateStatusItem()
        web.configuration.userContentController.add(self, name: "rss")
        UNUserNotificationCenter.current().delegate = self
        Timer.scheduledTimer(withTimeInterval: 60, repeats: true) { [weak self] _ in
            guard let self = self, self.ready, self.keepRunning, !self.window.isVisible else { return }
            self.web.evaluateJavaScript("RSS.notify()")
        }
        main.addItem(withTitle: "Quitter KiDashly", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        let edit = NSMenu(title: "Édition")
        menu.addItem(withTitle: "Édition", action: nil, keyEquivalent: "").submenu = edit
        for (title, action, key) in [("Annuler","undo:","z"),("Couper","cut:","x"),("Copier","copy:","c"),("Coller","paste:","v"),("Tout sélectionner","selectAll:","a")] {
            edit.addItem(withTitle: title, action: NSSelectorFromString(action), keyEquivalent: key)
        }
        NSApp.mainMenu = menu
        window.isReleasedWhenClosed = false
        window.title = "KiDashly — Démarrage…"
        window.contentView = web
        web.uiDelegate = self
        web.navigationDelegate = self
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)

        server.executableURL = Bundle.main.url(forAuxiliaryExecutable: "KiDashlyServer")
        server.arguments = ["8767"]
        var env = ProcessInfo.processInfo.environment
        env["KIDASHLY_NO_BROWSER"] = "1"
        env["KIDASHLY_HOME"] = env["KIDASHLY_HOME"] ?? NSHomeDirectory() + "/Documents/KiDashly Desktop"
        server.environment = env
        server.standardOutput = output
        server.terminationHandler = { _ in
            DispatchQueue.main.async {
                if !self.closing { self.fail("Le serveur local s’est arrêté. Vérifie que le port 8767 est libre et que KiDashly peut accéder au dossier Documents.") }
            }
        }
        do { try server.run() } catch { fail(error.localizedDescription); return }
        // Attendre le signal du processus lancé ici, jamais un serveur tiers sur ce port.
        DispatchQueue.global().async {
            let data = self.output.fileHandleForReading.availableData
            guard !data.isEmpty else { return }
            DispatchQueue.main.async {
                guard self.server.isRunning else { return }
                self.window.title = "KiDashly"
                self.web.load(URLRequest(url: URL(string: self.base + "/")!))
                self.ready = true
            }
        }
    }

    func fail(_ message: String) {
        ready = false
        let alert = NSAlert()
        alert.messageText = "KiDashly indisponible"
        alert.informativeText = message
        alert.runModal()
        NSApp.terminate(nil)
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        guard ready else { return .terminateNow }
        web.evaluateJavaScript("typeof dirty !== 'undefined' && dirty") { value, _ in
            let quit = value as? Bool != true || self.prompt("Quitter sans enregistrer les modifications ?", confirm: true)
            if !quit { self.window.makeKeyAndOrderFront(nil) }
            sender.reply(toApplicationShouldTerminate: quit)
        }
        return .terminateLater
    }
    func applicationWillTerminate(_ notification: Notification) {
        closing = true
        if server.isRunning { server.terminate() }
    }
    func prompt(_ message: String, confirm: Bool) -> Bool {
        let alert = NSAlert()
        alert.messageText = message
        alert.addButton(withTitle: "OK")
        if confirm { alert.addButton(withTitle: "Annuler") }
        return alert.runModal() == .alertFirstButtonReturn
    }
    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        _ = prompt(message, confirm: false); completionHandler()
    }
    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        completionHandler(prompt(message, confirm: true))
    }
    func webView(_ webView: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let panel = NSOpenPanel()
        panel.allowsMultipleSelection = parameters.allowsMultipleSelection
        panel.beginSheetModal(for: window) { response in completionHandler(response == .OK ? panel.urls : nil) }
    }
    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else { decisionHandler(.cancel); return }
        if navigationAction.targetFrame?.isMainFrame == false {
            decisionHandler(url.scheme == "https" || url.absoluteString == "about:blank" ? .allow : .cancel)
            return
        }
        guard navigationAction.sourceFrame.isMainFrame else { decisionHandler(.cancel); return }
        let editorPath = url.path == "/" || url.path.range(of: "^/w/[a-z0-9-]+/?$", options: .regularExpression) != nil
        if navigationAction.targetFrame != nil && url.absoluteString.hasPrefix(base + "/") && editorPath {
            decisionHandler(.allow); return
        }
        if ["http","https","mailto"].contains(url.scheme ?? "") { NSWorkspace.shared.open(url) }
        decisionHandler(.cancel)
    }
}

let app = NSApplication.shared
let desktop = Desktop()
app.delegate = desktop
app.setActivationPolicy(.regular)
app.run()
