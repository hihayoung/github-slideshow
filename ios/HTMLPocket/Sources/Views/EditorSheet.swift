import SwiftUI
import UIKit

/// Edits one page of an item: the app's own copy of the file, not the original.
struct EditorSheet: View {
    let title: String
    let initialText: String
    var onSave: (String) -> Void

    @Environment(\.dismiss) private var dismiss
    @State private var text: String
    @State private var confirmDiscard = false

    init(title: String, text: String, onSave: @escaping (String) -> Void) {
        self.title = title
        self.initialText = text
        self.onSave = onSave
        _text = State(initialValue: text)
    }

    private var changed: Bool { text != initialText }

    var body: some View {
        NavigationStack {
            CodeTextView(text: $text)
                .ignoresSafeArea(.container, edges: .bottom)
                .navigationTitle(title)
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) {
                        Button("취소") { if changed { confirmDiscard = true } else { dismiss() } }
                    }
                    ToolbarItem(placement: .confirmationAction) {
                        Button("저장") { onSave(text); dismiss() }
                            .disabled(!changed)
                    }
                }
                .confirmationDialog("고친 내용을 버릴까요?", isPresented: $confirmDiscard, titleVisibility: .visible) {
                    Button("버리기", role: .destructive) { dismiss() }
                    Button("계속 편집", role: .cancel) {}
                }
        }
        // Swiping the sheet away would lose edits silently.
        .interactiveDismissDisabled(changed)
    }
}

/// A plain-text code editor: monospaced, and with none of the typing help that breaks code
/// (autocorrect, capitals, smart quotes and dashes).
struct CodeTextView: UIViewRepresentable {
    @Binding var text: String
    @ScaledMetric(relativeTo: .footnote) private var fontSize: CGFloat = 14

    func makeCoordinator() -> Coordinator { Coordinator(text: $text) }

    func makeUIView(context: Context) -> UITextView {
        let view = UITextView()
        view.delegate = context.coordinator
        view.text = text
        view.font = .monospacedSystemFont(ofSize: fontSize, weight: .regular)
        view.autocorrectionType = .no
        view.autocapitalizationType = .none
        view.spellCheckingType = .no
        view.smartQuotesType = .no
        view.smartDashesType = .no
        view.smartInsertDeleteType = .no
        view.keyboardDismissMode = .interactive
        view.alwaysBounceVertical = true
        view.textContainerInset = UIEdgeInsets(top: 12, left: 8, bottom: 24, right: 8)
        view.accessibilityIdentifier = "codeEditor"
        // Open ready to type, with the caret at the top of the file.
        DispatchQueue.main.async {
            view.becomeFirstResponder()
            view.selectedRange = NSRange(location: 0, length: 0)
        }
        return view
    }

    func updateUIView(_ view: UITextView, context: Context) {
        if view.text != text { view.text = text }
        view.font = .monospacedSystemFont(ofSize: fontSize, weight: .regular)
    }

    final class Coordinator: NSObject, UITextViewDelegate {
        var text: Binding<String>
        init(text: Binding<String>) { self.text = text }
        func textViewDidChange(_ view: UITextView) { text.wrappedValue = view.text }
    }
}
