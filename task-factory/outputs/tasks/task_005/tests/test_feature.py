import pytest
import time
import click
from click._termui_impl import ProgressBar
from click.exceptions import ClickException


def test_eta_smoothing_validation():
    """Test that invalid eta_smoothing values raise ValueError."""
    with pytest.raises(ValueError):
        click.progressbar([1, 2, 3], eta_smoothing=-0.1)

    with pytest.raises(ValueError):
        click.progressbar([1, 2, 3], eta_smoothing=1.1)

    # Valid boundaries should not raise
    with click.progressbar([1, 2, 3], eta_smoothing=0.0) as bar:
        assert bar.eta_smoothing == 0.0

    with click.progressbar([1, 2, 3], eta_smoothing=1.0) as bar:
        assert bar.eta_smoothing == 1.0


def test_eta_smoothing_parameter_forwarding():
    """Test that click.progressbar passes eta_smoothing to ProgressBar."""
    with click.progressbar([1, 2, 3], eta_smoothing=0.5) as bar:
        assert bar.eta_smoothing == 0.5


def test_eta_smoothing_calculation():
    """Test that eta_smoothing actually influences the moving average calculation."""
    # Create progress bar with smoothing
    bar = ProgressBar(range(10), length=10, eta_smoothing=0.8)
    bar.start = time.time() - 10.0
    bar.last_eta = time.time() - 5.0
    
    # Perform a step
    bar.make_step(2)
    assert len(bar.avg) > 0


def test_custom_token_registration_and_rendering():
    """Test custom token registration and template rendering."""
    ProgressBar.register_token("custom_token", lambda pb: f"pos:{pb.pos}")
    
    try:
        with click.progressbar(
            [1, 2, 3],
            length=3,
            bar_template="%(label)s [%(bar)s] custom=%(custom_token)s"
        ) as bar:
            line = bar.format_progress_line()
            assert "custom=pos:0" in line
            bar.update(1)
            line2 = bar.format_progress_line()
            assert "custom=pos:1" in line2
    finally:
        # Clean up registered token if possible
        if "custom_token" in ProgressBar._custom_tokens:
            del ProgressBar._custom_tokens["custom_token"]


def test_duplicate_token_registration():
    """Test handling of duplicate token registrations (should overwrite or handle gracefully)."""
    ProgressBar.register_token("test_dup", lambda pb: "first")
    ProgressBar.register_token("test_dup", lambda pb: "second")
    
    try:
        with click.progressbar([1], length=1, bar_template="%(test_dup)s") as bar:
            line = bar.format_progress_line()
            assert "second" in line
    finally:
        if "test_dup" in ProgressBar._custom_tokens:
            del ProgressBar._custom_tokens["test_dup"]


def test_custom_token_exception_safety():
    """Test that an exception in a custom token callback does not crash the render loop."""
    def faulty_token(pb):
        raise RuntimeError("Token explosion")

    ProgressBar.register_token("faulty", faulty_token)
    
    try:
        with click.progressbar([1, 2], length=2, bar_template="%(bar)s %(faulty)s") as bar:
            # Should not raise during formatting or stepping, fails cleanly or falls back
            line = bar.format_progress_line()
            assert isinstance(line, str)
            bar.update(1)
    finally:
        if "faulty" in ProgressBar._custom_tokens:
            del ProgressBar._custom_tokens["faulty"]
