"""
IVMS Face Recognition Event Server
===================================
Receives face verification events from Hikvision DS-K1T680D access controller
and forwards attendance data to web application.

Author: Shazwan Danial
Version: 2.0.0
Date: 2025-10-06
"""

import socket
import threading
import json
import re
import requests
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple, Set
from dataclasses import dataclass
from collections import deque
from hashlib import md5

# ============================================================================
# CONFIGURATION
# ============================================================================

@dataclass
class ServerConfig:
    """Server configuration settings"""
    port: int = 8081
    host: str = ''  # Empty string = all interfaces
    # forward_url: str = 'https://attendance.shazwan-danial.my/api/ivms/hikvision/alarm'
    forward_url: str = 'http://127.0.0.1:8000/api/ivms/hikvision/alarm'

    min_date: datetime = datetime(2025, 10, 6)
    timeout: int = 10
    buffer_size: int = 4096
    log_file: str = 'face_verify_alerts.log'
    dedup_window: int = 300  # Seconds to remember events (5 minutes)
    max_dedup_cache: int = 1000  # Maximum events to track
    
    @property
    def device_ip(self) -> str:
        """Expected device IP address"""
        return '130.100.100.80'

# Initialize configuration
config = ServerConfig()

# Event deduplication cache (thread-safe)
event_cache_lock = threading.Lock()
event_cache: deque = deque(maxlen=config.max_dedup_cache)  # Stores (hash, timestamp) tuples

# ============================================================================
# LOGGING SETUP
# ============================================================================

def setup_logging(log_file: str, level: int = logging.INFO) -> logging.Logger:
    """
    Configure logging with file and console handlers
    
    Args:
        log_file: Path to log file
        level: Logging level
        
    Returns:
        Configured logger instance
    """
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

logger = setup_logging(config.log_file)

# ============================================================================
# JSON PARSING
# ============================================================================

def parse_multipart_json(body_bytes: bytes) -> Optional[Dict[str, Any]]:
    """
    Parse JSON from multipart/form-data HTTP body
    
    Args:
        body_bytes: Raw HTTP body bytes from device
        
    Returns:
        Parsed JSON as dictionary, or None if parsing fails
    """
    try:
        body_str = body_bytes.decode('utf-8', errors='ignore')
        
        # Look for JSON content between MIME boundary markers
        json_match = re.search(
            r'Content-Type: application/json.*?\n\n(\{.*?\})\s*--MIME_boundary',
            body_str,
            re.DOTALL
        )
        if json_match:
            json_str = json_match.group(1)
            return json.loads(json_str)
        
        # Fallback: try to find JSON directly
        json_match = re.search(r'(\{.*\})', body_str, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
            return json.loads(json_str)
            
        return None
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error parsing JSON: {e}")
        return None

# ============================================================================
# EVENT PROCESSING
# ============================================================================

def create_event_hash(event_data: Dict[str, Any]) -> str:
    """
    Create unique hash for an event to detect duplicates
    
    Args:
        event_data: Event data dictionary
        
    Returns:
        MD5 hash string of key event attributes
    """
    # Use key fields that make an event unique
    ac_event = event_data.get('AccessControllerEvent', {})
    unique_key = f"{event_data.get('dateTime', '')}_{ac_event.get('employeeNoString', '')}_{ac_event.get('attendanceStatus', '')}_{ac_event.get('serialNo', '')}"
    return md5(unique_key.encode()).hexdigest()

def is_duplicate_event(event_hash: str) -> bool:
    """
    Check if event has been processed recently (deduplication)
    
    Args:
        event_hash: Hash of the event
        
    Returns:
        True if duplicate, False if new event
    """
    current_time = datetime.now()
    
    with event_cache_lock:
        # Clean old entries from cache
        cutoff_time = current_time - timedelta(seconds=config.dedup_window)
        while event_cache and event_cache[0][1] < cutoff_time:
            event_cache.popleft()
        
        # Check if this event hash exists in cache
        for cached_hash, _ in event_cache:
            if cached_hash == event_hash:
                return True
        
        # Add new event to cache
        event_cache.append((event_hash, current_time))
        return False

def extract_attendance_info(event_data: Dict[str, Any]) -> Tuple[str, str, str, str, str]:
    """
    Extract attendance information from event data
    
    Args:
        event_data: Parsed event JSON
        
    Returns:
        Tuple of (employee_name, employee_id, attendance_status, event_time, face_id)
    """
    ac_event = event_data.get('AccessControllerEvent', {})
    employee_name = ac_event.get('name', 'Unknown')
    employee_no = event_data.get('employeeNo')
    card_no = event_data.get('cardNo')
    employee_no_string = ac_event.get('employeeNoString', employee_no)
    card_no = card_no or ac_event.get('cardNo')
    attendance_status = ac_event.get('attendanceStatus', 'undefined')
    event_time = event_data.get('dateTime', '')
    face_id = employee_no_string or employee_no or card_no or 'Unknown'
    
    return employee_name, employee_no_string, attendance_status, event_time, face_id

def should_process_event(event_time_str: str) -> bool:
    """
    Check if event should be processed based on date filter
    
    Args:
        event_time_str: ISO format datetime string
        
    Returns:
        True if event should be processed, False otherwise
    """
    if not event_time_str:
        return True  # Process if no date available
        
    try:
        event_datetime = datetime.fromisoformat(event_time_str.replace('+08:00', ''))
        return event_datetime >= config.min_date
    except (ValueError, AttributeError) as e:
        logger.warning(f"Could not parse date '{event_time_str}': {e}")
        return True  # Process if date parsing fails

def log_attendance_event(name: str, employee_id: str, status: str, time: str) -> None:
    """
    Log attendance event in clean format
    
    Args:
        name: Employee name
        employee_id: Employee ID number
        status: checkIn or checkOut
        time: Event timestamp
    """
    logger.info("")
    logger.info("=" * 60)
    logger.info(f"[ATTENDANCE] {status.upper()}")
    logger.info(f"  Name: {name}")
    logger.info(f"  ID: {employee_id}")
    logger.info(f"  Time: {time}")
    logger.info("=" * 60)
    logger.info("")

def forward_to_server(event_data: Dict[str, Any]) -> bool:
    """
    Forward event data to web application
    
    Args:
        event_data: Event data dictionary to forward
        
    Returns:
        True if forwarding successful, False otherwise
    """
    try:
        response = requests.post(
            config.forward_url,
            json=event_data,
            timeout=config.timeout
        )
        response.raise_for_status()
        return True
    except requests.Timeout:
        logger.error("[FORWARD ERROR] Request timeout")
        return False
    except requests.RequestException as e:
        logger.error(f"[FORWARD ERROR] {str(e)}")
        return False

def send_http_response(client_socket: socket.socket) -> None:
    """
    Send HTTP 200 OK response to device
    
    Args:
        client_socket: Connected socket to send response to
    """
    response = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK"
    client_socket.sendall(response)

# ============================================================================
# REQUEST HANDLING
# ============================================================================

def receive_http_request(client_socket: socket.socket) -> bytes:
    """
    Receive complete HTTP request from socket
    
    Args:
        client_socket: Connected socket to receive from
        
    Returns:
        Complete HTTP request as bytes
    """
    request_data = b''
    while True:
        chunk = client_socket.recv(config.buffer_size)
        if not chunk:
            break
        request_data += chunk
        if b'\r\n\r\n' in request_data:
            # Check if there's a Content-Length header
            headers = request_data.split(b'\r\n\r\n')[0]
            if b'Content-Length:' in headers:
                content_length = int(
                    [line for line in headers.split(b'\r\n') 
                     if b'Content-Length:' in line][0].split(b':')[1].strip()
                )
                body_start = request_data.find(b'\r\n\r\n') + 4
                body = request_data[body_start:]
                if len(body) >= content_length:
                    break
            else:
                break
    return request_data

def handle_client(client_socket: socket.socket, client_address: Tuple[str, int]) -> None:
    """
    Handle incoming connection from DS-K1T680D device
    
    Args:
        client_socket: Connected socket from client
        client_address: Tuple of (IP address, port)
    """
    try:
        # Receive HTTP request
        request_data = receive_http_request(client_socket)
        
        if b'\r\n\r\n' in request_data:
            body = request_data.split(b'\r\n\r\n', 1)[1]
            
            # Parse JSON from multipart data
            event_data = parse_multipart_json(body)
            
            if event_data:
                # Extract event time
                event_time_str = event_data.get('dateTime', '')
                
                # Check if event should be processed based on date
                if not should_process_event(event_time_str):
                    send_http_response(client_socket)
                    return
                
                # Check for duplicate events
                event_hash = create_event_hash(event_data)
                if is_duplicate_event(event_hash):
                    logger.info("[DUPLICATE] Event already processed recently - skipping")
                    send_http_response(client_socket)
                    return
                
                # Extract attendance information
                employee_name, employee_id, attendance_status, event_time, face_id = \
                    extract_attendance_info(event_data)
                
                # Log only check-in/check-out events
                if attendance_status in ['checkIn', 'checkOut']:
                    log_attendance_event(employee_name, employee_id, attendance_status, event_time_str)
                
                # Prepare data for forwarding
                forward_data = {
                    'raw_event': event_data,
                    'event_type': event_data.get('eventType', 'Unknown'),
                    'face_id': face_id,
                    'employee_name': employee_name,
                    'attendance_status': attendance_status,
                    'time': event_time,
                    'device_ip': event_data.get('ipAddress', 'Unknown'),
                    'device_mac': event_data.get('macAddress', 'Unknown')
                }
                
                # Forward to web application
                forward_to_server(forward_data)
            else:
                logger.warning("[PARSE ERROR] Could not parse JSON")
        
        # Send HTTP 200 OK response
        send_http_response(client_socket)
        
    except Exception as e:
        logger.error(f"[ERROR] {e}")
    finally:
        client_socket.close()

# ============================================================================
# SERVER
# ============================================================================

def get_local_ip() -> str:
    """
    Get local IP address
    
    Returns:
        Local IP address string
    """
    try:
        hostname = socket.gethostname()
        return socket.gethostbyname(hostname)
    except socket.error:
        return '127.0.0.1'

def start_socket_server() -> None:
    """
    Start TCP socket server to receive events from Hikvision device
    
    Listens for incoming connections and spawns threads to handle each request.
    """
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # Bind to all interfaces
    try:
        server_socket.bind((config.host, config.port))
        logger.info("[BIND] Successfully bound to all interfaces")
    except OSError as e:
        logger.error(f"[BIND] Failed: {e}")
        return
    
    server_socket.listen(5)
    local_ip = get_local_ip()
    
    # Display startup information
    logger.info("=" * 60)
    logger.info("[SERVER] IVMS SERVER STARTED")
    logger.info("=" * 60)
    logger.info(f"[LISTEN] Port {config.port} on all interfaces")
    logger.info(f"[ACCESS] http://{local_ip}:{config.port}")
    logger.info(f"[WAITING] For events from DS-K1T680D ({config.device_ip})")
    logger.info(f"[FILTER] Only processing events from {config.min_date.strftime('%B %Y')} onwards")
    logger.info(f"[FORWARD] Events will be sent to:")
    logger.info(f"          {config.forward_url}")
    logger.info("[CONTROL] Press Ctrl+C to stop")
    logger.info("=" * 60)
    
    try:
        while True:
            client_socket, client_address = server_socket.accept()
            # Handle each connection in a separate thread
            client_thread = threading.Thread(
                target=handle_client,
                args=(client_socket, client_address),
                daemon=True
            )
            client_thread.start()
    except KeyboardInterrupt:
        logger.info("\n[STOP] Server stopping...")
    finally:
        server_socket.close()
        logger.info("[STOP] Server stopped")

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main() -> None:
    """Main entry point for the server"""
    try:
        start_socket_server()
    except KeyboardInterrupt:
        logger.info("\n[SHUTDOWN] Server stopped by user")
    except Exception as e:
        logger.error(f"[FATAL ERROR] {e}")
        raise

if __name__ == "__main__":
    main()
