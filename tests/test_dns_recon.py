"""Tests for DNS recon module."""

import pytest
from unittest.mock import patch, MagicMock
import socket

from pentest_ai.tools.dns_recon import dns_recon


class TestDnsRecon:
    """Test cases for dns_recon function."""

    @patch("pentest_ai.tools.dns_recon.socket.getaddrinfo")
    @patch("pentest_ai.tools.dns_recon.socket.gethostbyaddr")
    def test_dns_recon_success(self, mock_gethostbyaddr, mock_getaddrinfo):
        """Test successful DNS recon."""
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, None, None, None, ("93.184.216.34",)),
        ]
        mock_gethostbyaddr.return_value = ("example.com", [], ["93.184.216.34"])
        
        result = dns_recon("example.com")
        
        assert result["a_records"] == ["93.184.216.34"]
        assert result["aaaa_records"] == []
        assert result["reverse"] == ["example.com"]

    @patch("pentest_ai.tools.dns_recon.socket.getaddrinfo")
    def test_dns_recon_no_resolution(self, mock_getaddrinfo):
        """Test DNS recon when resolution fails."""
        mock_getaddrinfo.side_effect = socket.gaierror()
        
        result = dns_recon("nonexistent.domain.xyz")
        
        assert "error" in result
        assert "Failed to resolve" in result["error"]

    @patch("pentest_ai.tools.dns_recon.socket.getaddrinfo")
    @patch("pentest_ai.tools.dns_recon.socket.gethostbyaddr")
    def test_dns_recon_ipv6(self, mock_gethostbyaddr, mock_getaddrinfo):
        """Test DNS recon with IPv6 addresses."""
        mock_getaddrinfo.return_value = [
            (socket.AF_INET6, None, None, None, ("2001:db8::1",)),
        ]
        mock_gethostbyaddr.return_value = ("example.com", [], ["2001:db8::1"])
        
        result = dns_recon("example.com")
        
        assert result["a_records"] == []
        assert result["aaaa_records"] == ["2001:db8::1"]
        assert result["reverse"] == ["example.com"]

    @patch("pentest_ai.tools.dns_recon.socket.getaddrinfo")
    @patch("pentest_ai.tools.dns_recon.socket.gethostbyaddr")
    def test_dns_recon_no_reverse(self, mock_gethostbyaddr, mock_getaddrinfo):
        """Test DNS recon when reverse lookup fails."""
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, None, None, None, ("93.184.216.34",)),
        ]
        mock_gethostbyaddr.side_effect = socket.herror()
        
        result = dns_recon("example.com")
        
        assert result["a_records"] == ["93.184.216.34"]
        assert result["reverse"] == []
