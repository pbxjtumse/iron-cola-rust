#[cfg(feature = "leaf")]
#[test]
fn direct_and_facade_share_the_type() {
    let direct = leaf_probe::Probe::new(44);
    let via_facade: iron_cola_b0_facade_probe::Probe = direct;
    assert_eq!(via_facade.marker(), 44);
}
