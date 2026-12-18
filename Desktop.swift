import AppKit
import WebKit

final class Desktop: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate {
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
        if navigationAction.targetFrame != nil && url.absoluteString == base + "/" {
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
