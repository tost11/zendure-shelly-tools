import base64
import requests
import time
from typing import Optional, Dict, Any, List


class ShellyScriptClient:
    """
    Client for managing scripts on Shelly Gen2 devices via RPC API.
    """

    def __init__(self, host: str, port: int = 80):
        self.base_url = f"http://{host}:{port}/rpc"
        self.request_id = 0
        self.host = host
        self.port = port

    def _call_rpc(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make RPC call to Shelly device.

        Args:
            method: RPC method name
            params: Method parameters

        Returns:
            Response dictionary

        Raises:
            requests.RequestException: On network errors
            ValueError: On API errors
        """
        self.request_id += 1
        payload = {
            "id": self.request_id,
            "method": method,
            "params": params or {}
        }

        try:
            response = requests.post(self.base_url, json=payload, timeout=10)
            response.raise_for_status()
            result = response.json()

            if "error" in result:
                raise ValueError(f"RPC error: {result['error']}")

            return result
        except requests.RequestException as e:
            raise requests.RequestException(f"Failed to call {method}: {e}")

    def list_scripts(self) -> List[Dict[str, Any]]:
        """
        List all scripts on the device.

        Returns:
            List of script info dictionaries
        """
        result = self._call_rpc("Script.List")
        return result.get("result", {}).get("scripts", [])

    def create_script(self, name: str) -> int:
        """
        Create a new script.

        Args:
            name: Script name

        Returns:
            Script ID
        """
        result = self._call_rpc("Script.Create", {"name": name})
        return result["result"]["id"]

    def upload_code(self, script_id: int, code: str, append: bool = False):
        """
        Upload script code in chunks if needed.

        Args:
            script_id: Script ID
            code: JavaScript code as string
            append: Whether to append to existing code
        """
        # Shelly Gen2/Gen3 accepts code directly as string, NOT base64
        # But has a limit on request size, upload in chunks if needed
        CHUNK_SIZE = 1024

        if len(code) <= CHUNK_SIZE:
            # Small script, upload in one go
            self._call_rpc("Script.PutCode", {
                "id": script_id,
                "code": code,
                "append": append
            })
        else:
            # Large script, upload in chunks
            for i in range(0, len(code), CHUNK_SIZE):
                chunk = code[i:i + CHUNK_SIZE]
                self._call_rpc("Script.PutCode", {
                    "id": script_id,
                    "code": chunk,
                    "append": (i > 0) or append  # Append for all chunks after first
                })

    def start_script(self, script_id: int) -> Dict[str, Any]:
        """
        Start script execution.

        Args:
            script_id: Script ID

        Returns:
            Start response

        Note:
            If script has immediate errors (like validation errors), this may return
            an error response. Call get_status() to get the actual error message.
        """
        try:
            return self._call_rpc("Script.Start", {"id": script_id})
        except ValueError as e:
            # Script started but threw an error immediately (e.g., validation error)
            # This is expected for validation tests
            if "error" in str(e).lower():
                return {"error": str(e)}
            raise

    def stop_script(self, script_id: int):
        """
        Stop script execution.

        Args:
            script_id: Script ID
        """
        try:
            self._call_rpc("Script.Stop", {"id": script_id})
        except (requests.RequestException, ValueError):
            pass

    def get_status(self, script_id: int) -> Dict[str, Any]:
        """
        Get script status and errors.

        Args:
            script_id: Script ID

        Returns:
            Status dictionary with 'running', 'errors', etc.
        """
        result = self._call_rpc("Script.GetStatus", {"id": script_id})
        return result.get("result", {})

    def delete_script(self, script_id: int):
        """
        Delete a script.

        Args:
            script_id: Script ID
        """
        try:
            self._call_rpc("Script.Delete", {"id": script_id})
        except (requests.RequestException, ValueError):
            pass

    def delete_by_name(self, name: str) -> bool:
        """
        Delete script by name if it exists.

        Args:
            name: Script name

        Returns:
            True if script was found and deleted, False otherwise
        """
        try:
            scripts = self.list_scripts()
            for script in scripts:
                if script.get("name") == name:
                    self.delete_script(script["id"])
                    return True
            return False
        except (requests.RequestException, ValueError):
            return False

    def create_and_upload(self, name: str, code: str) -> int:
        """
        Create a new script and upload code in one operation.

        Args:
            name: Script name
            code: JavaScript code

        Returns:
            Script ID
        """
        script_id = self.create_script(name)
        self.upload_code(script_id, code)
        return script_id

    def wait_for_error(self, script_id: int, timeout: float = 5.0, check_interval: float = 0.5) -> Optional[str]:
        """
        Wait for script to report an error.

        Args:
            script_id: Script ID
            timeout: Maximum time to wait in seconds
            check_interval: Time between status checks in seconds

        Returns:
            Error message if found, None if timeout or no error
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                status = self.get_status(script_id)

                # Check error_msg field first (contains full error text)
                error_msg = status.get("error_msg")
                if error_msg and isinstance(error_msg, str):
                    return error_msg

                # Fallback to errors array
                errors = status.get("errors")
                if errors:
                    if isinstance(errors, list) and len(errors) > 0:
                        # If it's just generic "error", check error_msg
                        if errors[0] == "error" and error_msg:
                            return error_msg
                        return errors[0]
                    elif isinstance(errors, str):
                        return errors

                # Check if script stopped due to error
                if not status.get("running", False):
                    # Try one more time to get error
                    time.sleep(0.1)
                    status = self.get_status(script_id)
                    error_msg = status.get("error_msg")
                    if error_msg:
                        return error_msg
                    errors = status.get("errors")
                    if errors:
                        if isinstance(errors, list) and len(errors) > 0:
                            return errors[0]
                        elif isinstance(errors, str):
                            return errors
                    return "Script stopped without specific error message"

                time.sleep(check_interval)
            except (requests.RequestException, ValueError):
                time.sleep(check_interval)

        return None

    def cleanup_test_scripts(self, prefix: str = "test_"):
        """
        Delete all scripts starting with the given prefix.

        Args:
            prefix: Script name prefix to match
        """
        try:
            scripts = self.list_scripts()
            for script in scripts:
                name = script.get("name", "")
                if name.startswith(prefix):
                    self.delete_script(script["id"])
        except (requests.RequestException, ValueError):
            pass
