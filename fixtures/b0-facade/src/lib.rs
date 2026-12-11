//! Engineering-only facade; its optional re-export must preserve leaf type identity.
#![forbid(unsafe_code)]
#![deny(missing_docs)]

#[cfg(feature = "leaf")]
pub use leaf_probe::Probe;
