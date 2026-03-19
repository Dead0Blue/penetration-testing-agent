"""Tests for target validation utilities."""

import pytest

from main import _is_valid_target


class TestIsValidTarget:
    """Test cases for _is_valid_target function."""

    def test_valid_ipv4(self):
        """Test valid IPv4 addresses."""
        assert _is_valid_target("192.168.1.1") is True
        assert _is_valid_target("8.8.8.8") is True
        assert _is_valid_target("255.255.255.255") is True

    def test_valid_ipv6(self):
        """Test valid IPv6 addresses."""
        assert _is_valid_target("::1") is True
        assert _is_valid_target("2001:db8::1") is True
        assert _is_valid_target("fe80::1") is True

    def test_valid_hostnames(self):
        """Test valid hostnames."""
        assert _is_valid_target("example.com") is True
        assert _is_valid_target("subdomain.example.com") is True
        assert _is_valid_target("localhost") is True
        assert _is_valid_target("a-b.example.com") is True

    def test_invalid_targets(self):
        """Test invalid targets."""
        assert _is_valid_target("not a valid host") is False
        assert _is_valid_target("-invalid.com") is False
        assert _is_valid_target("invalid-.com") is False
        assert _is_valid_target("a" * 254) is False  # Too long

    def test_edge_cases(self):
        """Test edge cases."""
        assert _is_valid_target("") is False
        assert _is_valid_target(".") is False
        assert _is_valid_target("..") is False
