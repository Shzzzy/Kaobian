use tauri::Manager;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .setup(|app| {
            // 生产模式下尝试拉起随应用打包的 Python 后端 sidecar。
            // 若未打包（开发模式），前端会提示需手动启动后端，本地静态展示不受影响。
            #[cfg(not(debug_assertions))]
            {
                use tauri_plugin_shell::ShellExt;
                let shell = app.shell();
                let _ = shell.sidecar("backend").map(|s| s.spawn());
            }
            if let Some(window) = app.get_webview_window("main") {
                let _ = window.set_title("备考学习历程工具");
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
