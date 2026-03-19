"""Tests for configuration module."""

import pytest
from pathlib import Path
from unittest.mock import patch, mock_open

from pentest_ai.config import (
    EngagementConfig,
    EngagementProfile,
    load_engagement_config,
    apply_profile_overrides,
    BUILTIN_PROFILES,
)


class TestEngagementConfig:
    """Test cases for EngagementConfig dataclass."""

    def test_default_values(self):
        """Test default values for EngagementConfig."""
        config = EngagementConfig()
        assert config.targets == []
        assert config.notes == ""
        assert config.profile is None
        assert config.allow_private is False
        assert config.http_delay_ms == 0
        assert config.model is None


class TestEngagementProfile:
    """Test cases for EngagementProfile dataclass."""

    def test_profile_defaults(self):
        """Test default values for EngagementProfile."""
        profile = EngagementProfile(name="test", description="Test profile")
        assert profile.enable_nmap is True
        assert profile.enable_dir_bruteforce is True
        assert profile.dir_scanner == "builtin"


class TestLoadEngagementConfig:
    """Test cases for load_engagement_config function."""

    @patch("builtins.open", mock_open(read_data="""
targets:
  - example.com
  - api.example.com
notes: Test engagement
profile: webapp-deep
model: gpt-4
scope:
  allow_private: true
  excluded_hosts:
    - bad.example.com
rate_limits:
  http_delay_ms: 100
tools:
  nmap: true
  dir_bruteforce: false
"""))
    def test_full_config(self, mock_file):
        """Test loading a full config file."""
        config = load_engagement_config(Path("/fake/config.yaml"))
        
        assert config.targets == ["example.com", "api.example.com"]
        assert config.notes == "Test engagement"
        assert config.profile == "webapp-deep"
        assert config.model == "gpt-4"
        assert config.allow_private is True
        assert config.excluded_hosts == ["bad.example.com"]
        assert config.http_delay_ms == 100
        assert config.enable_nmap is True
        assert config.enable_dir_bruteforce is False

    @patch("builtins.open", mock_open(read_data="targets: []"))
    def test_minimal_config(self, mock_file):
        """Test loading a minimal config."""
        config = load_engagement_config(Path("/fake/config.yaml"))
        
        assert config.targets == []
        assert config.notes == ""
        assert config.profile is None

    @patch("builtins.open", mock_open(read_data=""))
    def test_empty_file(self, mock_file):
        """Test handling of empty config file."""
        config = load_engagement_config(Path("/fake/config.yaml"))
        
        assert config.targets == []
        assert config.notes == ""


class TestApplyProfileOverrides:
    """Test cases for apply_profile_overrides function."""

    def test_light_recon_profile(self):
        """Test applying light-recon profile."""
        config = EngagementConfig()
        config.enable_nmap = None
        config.enable_dir_bruteforce = None
        
        result = apply_profile_overrides(config, "light-recon")
        
        assert result.enable_nmap is True
        assert result.enable_dir_bruteforce is False

    def test_webapp_deep_profile(self):
        """Test applying webapp-deep profile."""
        config = EngagementConfig()
        config.enable_nmap = None
        config.enable_dir_bruteforce = None
        
        result = apply_profile_overrides(config, "webapp-deep")
        
        assert result.enable_nmap is True
        assert result.enable_dir_bruteforce is True

    def test_no_override_when_explicitly_set(self):
        """Test that explicit config values are not overridden."""
        config = EngagementConfig()
        config.enable_nmap = False  # User explicitly disabled
        
        result = apply_profile_overrides(config, "webapp-deep")
        
        assert result.enable_nmap is False  # Should remain as user set

    def test_unknown_profile(self):
        """Test handling of unknown profile name."""
        config = EngagementConfig()
        config.enable_nmap = None
        
        result = apply_profile_overrides(config, "unknown-profile")
        
        assert result.enable_nmap is None  # Unchanged


class TestBuiltinProfiles:
    """Test cases for builtin profiles."""

    def test_all_profiles_exist(self):
        """Test that all expected profiles exist."""
        expected_profiles = ["light-recon", "webapp-deep", "internal-scan"]
        for profile in expected_profiles:
            assert profile in BUILTIN_PROFILES

    def test_light_recon_settings(self):
        """Test light-recon profile settings."""
        profile = BUILTIN_PROFILES["light-recon"]
        assert profile.enable_nmap is True
        assert profile.enable_dir_bruteforce is False

    def test_webapp_deep_settings(self):
        """Test webapp-deep profile settings."""
        profile = BUILTIN_PROFILES["webapp-deep"]
        assert profile.enable_nmap is True
        assert profile.enable_dir_bruteforce is True
