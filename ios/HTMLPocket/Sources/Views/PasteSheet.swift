import SwiftUI

/// Makes a new library file from HTML typed or pasted in the app.
struct PasteSheet: View {
    @Environment(\.dismiss) private var dismiss
    @State private var name = ""
    @State private var code = ""
    let onSave: (String, String) -> Void

    var body: some View {
        NavigationStack {
            Form {
                Section("이름") {
                    TextField("예: 메모.html", text: $name)
                        .textInputAutocapitalization(.never)
                }
                Section {
                    TextEditor(text: $code)
                        .font(.system(.footnote, design: .monospaced))
                        .frame(minHeight: 240)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                } header: {
                    Text("HTML 코드")
                } footer: {
                    PasteButton(payloadType: String.self) { strings in
                        if let text = strings.first { code = text }
                    }
                    .padding(.top, 8)
                }
            }
            .navigationTitle("코드 붙여넣기")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("취소") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("저장") {
                        onSave(name, code)
                        dismiss()
                    }
                    .disabled(code.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
            }
        }
    }
}
