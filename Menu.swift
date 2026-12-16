import AppKit
import Darwin

final class MenuApp: NSObject, NSApplicationDelegate {
    let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
    let status = NSMenuItem(title: "Vérification…", action: nil, keyEquivalent: "")
    let service = "local.favorismac.server"
    let base = "http://127.0.0.1:8765"
    var busy = false
    var timer: Timer?
    var domain: String { "gui/\(getuid())" }
    var plist: String { NSHomeDirectory() + "/Library/LaunchAgents/" + service + ".plist" }
    func applicationDidFinishLaunching(_ notification: Notification) {
        item.button?.title = "★"
        item.button?.toolTip = "FavorisMac"
        let menu = NSMenu()
        menu.autoenablesItems = false
        status.isEnabled = false
        menu.addItem(status)
        menu.addItem(.separator())
        add(menu, "Ouvrir la page d’accueil", #selector(live))
        add(menu, "Ouvrir l’éditeur", #selector(editor))
        add(menu, "Copier l’adresse de publication", #selector(copyURL))
        menu.addItem(.separator())
        add(menu, "Démarrer le serveur", #selector(start))
        add(menu, "Arrêter le serveur", #selector(stop))
        add(menu, "Redémarrer le serveur", #selector(restart))
        menu.addItem(.separator())
        add(menu, "Ouvrir les données Markdown", #selector(dataFolder))
        add(menu, "Ouvrir les journaux", #selector(logFolder))
        add(menu, "Quitter le menu (serveur inchangé)", #selector(quit))
        item.menu = menu
        refresh()
        timer = Timer.scheduledTimer(withTimeInterval: 4, repeats: true) { [weak self] _ in self?.refresh() }
    }
    func add(_ menu: NSMenu, _ title: String, _ action: Selector) {
        let entry = NSMenuItem(title: title, action: action, keyEquivalent: "")
        entry.target = self; menu.addItem(entry)
    }
    func refresh() {
        guard !busy else { return }
        var req = URLRequest(url: URL(string: base + "/api/health")!, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 2)
        req.httpMethod = "GET"
        URLSession.shared.dataTask(with: req) { [weak self] data, response, _ in
            let json = data.flatMap { try? JSONSerialization.jsonObject(with: $0) } as? [String: Any]
            let ok = (response as? HTTPURLResponse)?.statusCode == 200 && json?["app"] as? String == "FavorisMac"
            DispatchQueue.main.async { guard let self = self, !self.busy else { return }; self.status.title = ok ? "Serveur actif" : "Serveur indisponible"; self.item.button?.title = ok ? "★" : "☆" }
        }.resume()
    }
    func run(_ args: [String]) -> (Int32, String) {
        let p = Process(); p.executableURL = URL(fileURLWithPath: "/bin/launchctl"); p.arguments = args
        let pipe = Pipe(); p.standardOutput = pipe; p.standardError = pipe
        do { try p.run(); let d = pipe.fileHandleForReading.readDataToEndOfFile(); p.waitUntilExit(); return (p.terminationStatus, String(data: d, encoding: .utf8) ?? "") }
        catch { return (1, error.localizedDescription) }
    }
    func control(_ action: String) {
        guard !busy else { return }; busy = true; status.title = "Commande en cours…"
        DispatchQueue.global(qos: .userInitiated).async {
            let target = self.domain + "/" + self.service
            var result: (Int32, String) = (0, "")
            if action == "stop" { if self.run(["print", target]).0 == 0 { result = self.run(["bootout", target]) } }
            else {
                if self.run(["print", target]).0 != 0 { result = self.run(["bootstrap", self.domain, self.plist]) }
                if result.0 == 0 { result = self.run(["kickstart"] + (action == "restart" ? ["-k"] : []) + [target]) }
            }
            DispatchQueue.main.async { self.busy = false; self.refresh(); if result.0 != 0 { let alert = NSAlert(); alert.messageText = "Commande impossible"; alert.informativeText = result.1; alert.runModal() } }
        }
    }
    @objc func start() { control("start") }
    @objc func stop() { control("stop") }
    @objc func restart() { control("restart") }
    @objc func live() { NSWorkspace.shared.open(URL(string: base + "/live")!) }
    @objc func editor() { NSWorkspace.shared.open(URL(string: base + "/")!) }
    @objc func copyURL() { NSPasteboard.general.clearContents(); NSPasteboard.general.setString(base + "/live", forType: .string) }
    @objc func dataFolder() { NSWorkspace.shared.open(URL(fileURLWithPath: NSHomeDirectory() + "/Documents/FavorisMac")) }
    @objc func logFolder() { NSWorkspace.shared.open(URL(fileURLWithPath: NSHomeDirectory() + "/Library/Logs/FavorisMac")) }
    @objc func quit() { NSApp.terminate(nil) }
}
let app = NSApplication.shared
let delegate = MenuApp()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.run()
