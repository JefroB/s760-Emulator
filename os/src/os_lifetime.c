/* OS Next runs a C foreground loop and has no exit callbacks. Supply the
 * lifecycle hooks here so the linker leaves the SDK callback tables out.
 * A registration reference pulls in the SDK object and fails on duplicate
 * hook definitions, so introducing a callback requires revisiting this profile.
 */
void __s760_cxx_lifetime_init(void) {}
void __s760_cxx_finalize(void) {}
void __s760_cxx_quick_finalize(void) {}
