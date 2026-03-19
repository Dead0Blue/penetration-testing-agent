"""Tests for port scanning module."""

import pytest
import socket
from unittest.mock import patch, MagicMock

from pentest_ai.tools.port_scan import _get_address_family, _scan_single_port, fast_port_scan


class TestGetAddressFamily:
    """Test cases for _get_address_family function."""

    def test_ipv4_address(self):
        """Test IPv4 address detection."""
        assert _get_address_family("192.168.1.1") == socket.AF_INET
        assert _get_address_family("8.8.8.8") == socket.AF_INET

    def test_ipv6_address(self):
        """Test IPv6 address detection."""
        assert _get_address_family("::1") == socket.AF_INET6
        assert _get_address_family("2001:db8::1") == socket.AF_INET6

    @patch("pentest_ai.tools.port_scan.socket.getaddrinfo")
    def test_hostname_ipv4(self, mock_getaddrinfo):
        """Test hostname resolving to IPv4."""
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, None, None, None, ("93.184.216.34",)),
        ]
        assert _get_address_family("example.com") == socket.AF_INET

    @patch("pentest_ai.tools.port_scan.socket.getaddrinfo")
    def test_hostname_ipv6(self, mock_getaddrinfo):
        """Test hostname resolving to IPv6."""
        mock_getaddrinfo.return_value = [
            (socket.AF_INET6, None, None, None, ("2001:db8::1",)),
        ]
        assert _get_address_family("example.com") == socket.AF_INET6

    @patch("pentest_ai.tools.port_scan.socket.getaddrinfo")
    def test_hostname_resolution_fails(self, mock_getaddrinfo):
        """Test fallback when hostname resolution fails."""
        mock_getaddrinfo.side_effect = socket.gaierror()
        assert _get_address_family("nonexistent") == socket.AF_INET


class TestScanSinglePort:
    """Test cases for _scan_single_port function."""

    @patch("pentest_ai.tools.port_scan.socket.socket")
    def test_port_open(self, mock_socket_class):
        """Test scanning an open port."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 0
        mock_socket_class.return_value = mock_sock
        
        port, is_open = _scan_single_port("127.0.0.1", 80, socket.AF_INET)
        
        assert port == 80
        assert is_open is True
        mock_sock.close.assert_called_once()

    @patch("pentest_ai.tools.port_scan.socket.socket")
    def test_port_closed(self, mock_socket_class):
        """Test scanning a closed port."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 61  # Connection refused
        mock_socket_class.return_value = mock_sock
        
        port, is_open = _scan_single_port("127.0.0.1", 9999, socket.AF_INET)
        
        assert port == 9999
        assert is_open is False
        mock_sock.close.assert_called_once()

    @patch("pentest_ai.tools.port_scan.socket.socket")
    def test_os_error(self, mock_socket_class):
        """Test handling of OSError."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.side_effect = OSError("Network unreachable")
        mock_socket_class.return_value = mock_sock
        
        port, is_open = _scan_single_port("127.0.0.1", 80, socket.AF_INET)
        
        assert port == 80
        assert is_open is False
        mock_sock.close.assert_called_once()


class TestFastPortScan:
    """Test cases for fast_port_scan function."""

    @patch("pentest_ai.tools.port_scan._scan_single_port")
    @patch("pentest_ai.tools.port_scan._get_address_family")
    def test_scan_returns_results(self, mock_get_family, mock_scan):
        """Test that scan returns expected structure."""
        mock_get_family.return_value = socket.AF_INET
        mock_scan.side_effect = [(p, p == 80) for p in [21, 22, 23, 80, 443]]
        
        result = fast_port_scan("example.com", ports=[21, 22, 23, 80, 443])
        
        assert "open_ports" in result
        assert "scanned_ports" in result
        assert "address_family" in result
        assert result["address_family"] == "IPv4"
        assert 80 in result["open_ports"]

    @patch("pentest_ai.tools.port_scan._scan_single_port")
    @patch("pentest_ai.tools.port_scan._get_address_family")
    def test_scan_ipv6(self, mock_get_family, mock_scan):
        """Test IPv6 scanning."""
        mock_get_family.return_value = socket.AF_INET6
        mock_scan.side_effect = [(p, False) for p in [80, 443]]
        
        result = fast_port_scan("::1", ports=[80, 443])
        
        assert result["address_family"] == "IPv6"
