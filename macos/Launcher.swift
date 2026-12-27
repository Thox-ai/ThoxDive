// Copyright (c) 2026 THOX.ai LLC. MIT OR Apache-2.0. See NOTICE.md.
import AppKit
import CryptoKit

private enum PreviewError: String, Error {
    case package = "The preview is incomplete or has changed. Rebuild it from the original source."
    case terminal = "Terminal is unavailable. Restore the system Terminal app and try again."
    case snapshot = "The launcher view could not be rendered."
    case arguments = "Use --self-check or --snapshot <output.png> [light|dark]."
}

// Check only bundled, local resources. Never launch the engine during validation.
private func checkedScript() throws -> URL {
    let bundle = Bundle.main
    guard bundle.bundleIdentifier == "ai.thox.ThoxDive.preview" else { throw PreviewError.package }
    let contents = bundle.bundleURL.appendingPathComponent("Contents", isDirectory: true)
    let fm = FileManager.default
    for (path, expected) in payloadSHA256 {
        let url = contents.appendingPathComponent(path)
        guard url.resolvingSymlinksInPath().path == contents.resolvingSymlinksInPath().appendingPathComponent(path).path,
              (try url.resourceValues(forKeys: [.isRegularFileKey])).isRegularFile == true,
              let bytes = try? Data(contentsOf: url, options: .mappedIfSafe),
              !bytes.isEmpty,
              SHA256.hash(data: bytes).map({ String(format: "%02x", $0) }).joined() == expected
        else { throw PreviewError.package }
        if path.hasSuffix(".command") || path.hasPrefix("MacOS/") {
            guard fm.isExecutableFile(atPath: url.path) else { throw PreviewError.package }
        }
    }
    return contents.appendingPathComponent("Resources/ThoxDive.command")
}

@MainActor
private final class Background: NSView {
    override func draw(_ dirtyRect: NSRect) {
        NSColor.windowBackgroundColor.setFill()
        NSBezierPath(rect: dirtyRect).fill()
    }
}

@MainActor
private final class Launcher: NSObject, NSApplicationDelegate {
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 484, height: 288),
                          styleMask: [.titled, .closable, .miniaturizable],
                          backing: .buffered, defer: false)
    let startButton = NSButton(title: "Open Terminal", target: nil, action: nil)

    init(icon: NSImage) {
        super.init()
        window.title = "ThoxDive"
        window.isReleasedWhenClosed = false
        let surface = Background(frame: window.contentView!.bounds)
        window.contentView = surface
        let width: CGFloat = 436

        func label(_ text: String, width: CGFloat, font: NSFont, secondary: Bool = false) -> NSTextField {
            let item = NSTextField(wrappingLabelWithString: text)
            item.font = font
            item.textColor = secondary ? .secondaryLabelColor : .labelColor
            item.preferredMaxLayoutWidth = width
            item.widthAnchor.constraint(equalToConstant: width).isActive = true
            item.setContentCompressionResistancePriority(.required, for: .vertical)
            return item
        }

        let mark = NSImageView(image: icon)
        mark.wantsLayer = true
        mark.layer?.cornerRadius = 16
        mark.layer?.cornerCurve = .continuous
        mark.layer?.masksToBounds = true
        mark.imageScaling = .scaleProportionallyUpOrDown
        mark.setAccessibilityElement(false)
        mark.widthAnchor.constraint(equalToConstant: 72).isActive = true
        mark.heightAnchor.constraint(equalToConstant: 72).isActive = true
        let title = label("Start a text session", width: width - 88,
                          font: .systemFont(ofSize: 21, weight: .semibold))
        let model = label("ThoxQwen3.8-2B-Reason on local Ollama", width: width - 88,
                          font: .systemFont(ofSize: 13), secondary: true)
        let heading = NSStackView(views: [title, model])
        heading.orientation = .vertical
        heading.alignment = .leading
        heading.spacing = 4
        let header = NSStackView(views: [mark, heading])
        header.orientation = .horizontal
        header.alignment = .centerY
        header.spacing = 16

        let instructions = label("Start Ollama first. Check the active field before confirming each action. Press Esc twice to stop.",
                                 width: width, font: .systemFont(ofSize: 14))
        let privacy = label("Your request, window titles and tool results go to the local model. Safety checks may capture the screen locally. Terminal shows a redacted trace. Session settings reset on exit.",
                            width: width, font: .systemFont(ofSize: 13), secondary: true)
        let cancel = NSButton(title: "Cancel", target: self, action: #selector(quit))
        cancel.keyEquivalent = "\u{1b}"
        startButton.target = self
        startButton.action = #selector(openTerminal)
        startButton.keyEquivalent = "\r"
        for button in [cancel, startButton] { button.bezelStyle = .rounded }
        let spacer = NSView()
        spacer.setContentHuggingPriority(.defaultLow, for: .horizontal)
        let actions = NSStackView(views: [spacer, cancel, startButton])
        actions.orientation = .horizontal
        actions.alignment = .centerY
        actions.spacing = 8
        actions.widthAnchor.constraint(equalToConstant: width).isActive = true
        let stack = NSStackView(views: [header, instructions, privacy, actions])
        stack.orientation = .vertical
        stack.alignment = .leading
        stack.spacing = 14
        stack.setCustomSpacing(22, after: privacy)
        stack.translatesAutoresizingMaskIntoConstraints = false
        surface.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.leadingAnchor.constraint(equalTo: surface.leadingAnchor, constant: 24),
            stack.topAnchor.constraint(equalTo: surface.topAnchor, constant: 20),
            stack.widthAnchor.constraint(equalToConstant: width)
        ])
        window.setContentSize(NSSize(width: width + 48, height: ceil(stack.fittingSize.height) + 42))
        surface.layoutSubtreeIfNeeded()
        window.initialFirstResponder = startButton
        window.defaultButtonCell = startButton.cell as? NSButtonCell
        window.recalculateKeyViewLoop()
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let bar = NSMenu()
        let menu = NSMenu(title: "ThoxDive")
        menu.addItem(withTitle: "Quit ThoxDive", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        let appItem = NSMenuItem()
        appItem.submenu = menu
        bar.addItem(appItem)
        NSApp.mainMenu = bar
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    @objc private func quit() { NSApp.terminate(nil) }

    @objc private func openTerminal() {
        guard startButton.isEnabled else { return }
        do {
            let script = try checkedScript()
            let terminal = URL(fileURLWithPath: "/System/Applications/Utilities/Terminal.app", isDirectory: true)
            guard Bundle(url: terminal)?.bundleIdentifier == "com.apple.Terminal" else {
                throw PreviewError.terminal
            }
            startButton.isEnabled = false
            NSWorkspace.shared.open([script], withApplicationAt: terminal, configuration: .init()) {
                [weak self] application, error in
                DispatchQueue.main.async {
                    guard let self = self else { return }
                    if application != nil && error == nil {
                        // Terminal owns the process. Its launch alone says nothing about model availability.
                        self.quit()
                    } else {
                        self.startButton.isEnabled = true
                        self.showFailure("Terminal could not open the session. Check the app and try again.")
                    }
                }
            }
        } catch {
            showFailure((error as? PreviewError)?.rawValue ?? PreviewError.package.rawValue)
        }
    }

    private func showFailure(_ message: String) {
        let alert = NSAlert()
        alert.messageText = "ThoxDive couldn’t start"
        alert.informativeText = message
        alert.beginSheetModal(for: window, completionHandler: nil)
    }

    // Render only our own content view. Never read the screen or other applications.
    func snapshot(to url: URL, dark: Bool) throws {
        guard let content = window.contentView,
              let appearance = NSAppearance(named: dark ? .darkAqua : .aqua) else {
            throw PreviewError.snapshot
        }
        window.appearance = appearance
        content.layoutSubtreeIfNeeded()
        var png: Data?
        appearance.performAsCurrentDrawingAppearance {
            if let bitmap = content.bitmapImageRepForCachingDisplay(in: content.bounds) {
                content.cacheDisplay(in: content.bounds, to: bitmap)
                png = bitmap.representation(using: .png, properties: [:])
            }
        }
        guard let data = png else { throw PreviewError.snapshot }
        try data.write(to: url, options: .withoutOverwriting)
    }
}

@main
private struct ThoxDivePreview {
    @MainActor static func main() {
        let args = CommandLine.arguments.dropFirst().filter { !$0.hasPrefix("-psn_") }
        do {
            _ = try checkedScript()
            if args == ["--self-check"] {
                print("ThoxDive preview payload verified. No session started.")
                return
            }
            let render = args.count == 2 || args.count == 3
            guard args.isEmpty || (render && args[0] == "--snapshot" && args[1].hasSuffix(".png")
                && (args.count == 2 || ["dark", "light"].contains(args[2]))) else {
                throw PreviewError.arguments
            }
            let app = NSApplication.shared
            app.setActivationPolicy(render ? .prohibited : .regular)
            guard let icon = Bundle.main.url(forResource: "ThoxDive", withExtension: "icns").flatMap({ NSImage(contentsOf: $0) }) else {
                throw PreviewError.package
            }
            let launcher = Launcher(icon: icon)
            if render {
                try launcher.snapshot(to: URL(fileURLWithPath: args[1]), dark: args.last == "dark")
                return
            }
            app.delegate = launcher
            withExtendedLifetime(launcher) { app.run() }
        } catch {
            let message = (error as? PreviewError)?.rawValue ?? "Could not read the bundle or write the snapshot."
            FileHandle.standardError.write(Data(("ThoxDive: " + message + "\n").utf8))
            if args.isEmpty {
                let app = NSApplication.shared
                app.setActivationPolicy(.regular)
                let alert = NSAlert()
                alert.messageText = "ThoxDive couldn’t start"
                alert.informativeText = message
                alert.runModal()
            }
            exit(1)
        }
    }
}
