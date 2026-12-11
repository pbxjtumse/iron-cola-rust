//! Engineering-only fixture for checking stable type identity in cold consumption.
#![forbid(unsafe_code)]
#![deny(missing_docs)]

/// A marker with a predictable contract for build-pipeline tests.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Probe(u16);

impl Probe {
    /// Creates the non-product marker.
    pub const fn new(marker: u16) -> Self {
        Self(marker)
    }

    /// Reads the marker without allocation or I/O.
    pub const fn marker(self) -> u16 {
        self.0
    }
}

#[cfg(test)]
mod tests {
    use super::Probe;

    #[test]
    fn round_trips_zero_and_maximum() {
        assert_eq!(Probe::new(0).marker(), 0);
        assert_eq!(Probe::new(u16::MAX).marker(), u16::MAX);
    }
}
