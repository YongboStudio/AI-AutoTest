"""
API testing keywords for Robot Framework
"""
import requests
from robot.api.deco import keyword


class APIKeywords:
    """API testing keyword library"""
    
    ROBOT_LIBRARY_SCOPE = 'GLOBAL'
    
    def __init__(self):
        self.base_url = ""
        self.response = None
        self.session = requests.Session()
    
    @keyword("Set Base URL")
    def set_base_url(self, url):
        """Sets the base URL for API requests
        
        Args:
            url: Base URL for the API
        """
        self.base_url = url.rstrip('/')
    
    @keyword("Send GET Request")
    def send_get_request(self, endpoint, params=None):
        """Sends a GET request to the specified endpoint
        
        Args:
            endpoint: API endpoint path
            params: Query parameters (optional)
        
        Returns:
            Response object
        """
        url = f"{self.base_url}{endpoint}"
        self.response = self.session.get(url, params=params)
        return self.response
    
    @keyword("Send POST Request")
    def send_post_request(self, endpoint, data=None, json=None):
        """Sends a POST request to the specified endpoint
        
        Args:
            endpoint: API endpoint path
            data: Form data (optional)
            json: JSON data (optional)
        
        Returns:
            Response object
        """
        url = f"{self.base_url}{endpoint}"
        self.response = self.session.post(url, data=data, json=json)
        return self.response
    
    @keyword("Verify Response Status Code")
    def verify_response_status_code(self, expected_status):
        """Verifies the response status code
        
        Args:
            expected_status: Expected HTTP status code
        """
        actual_status = self.response.status_code
        if actual_status != int(expected_status):
            raise AssertionError(
                f"Expected status code {expected_status}, but got {actual_status}"
            )
    
    @keyword("Verify Response Contains Field")
    def verify_response_contains_field(self, field_name):
        """Verifies the response JSON contains a specific field
        
        Args:
            field_name: Name of the field to check
        """
        response_json = self.response.json()
        if field_name not in response_json:
            raise AssertionError(
                f"Response does not contain field '{field_name}'"
            )
    
    @keyword("Verify Response Field Value")
    def verify_response_field_value(self, field_name, expected_value):
        """Verifies a response field has the expected value
        
        Args:
            field_name: Name of the field
            expected_value: Expected value
        """
        response_json = self.response.json()
        if field_name not in response_json:
            raise AssertionError(
                f"Response does not contain field '{field_name}'"
            )
        
        actual_value = response_json[field_name]
        if str(actual_value) != str(expected_value):
            raise AssertionError(
                f"Expected field '{field_name}' to be '{expected_value}', "
                f"but got '{actual_value}'"
            )
    
    @keyword("Get Response JSON")
    def get_response_json(self):
        """Returns the response as JSON
        
        Returns:
            Response JSON data
        """
        return self.response.json()
    
    @keyword("Set Request Header")
    def set_request_header(self, header_name, header_value):
        """Sets a request header for subsequent requests
        
        Args:
            header_name: Header name
            header_value: Header value
        """
        self.session.headers[header_name] = header_value
