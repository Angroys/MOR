//! Embeds Info.plist in the executable, so plain http sites load without an app bundle.
fn main() {
    println!("cargo::rerun-if-changed=Info.plist");
    let dir = std::env::var("CARGO_MANIFEST_DIR").expect("cargo sets CARGO_MANIFEST_DIR");
    for arg in ["-sectcreate", "__TEXT", "__info_plist", &format!("{dir}/Info.plist")] {
        println!("cargo::rustc-link-arg-bins=-Xlinker");
        println!("cargo::rustc-link-arg-bins={arg}");
    }
}
