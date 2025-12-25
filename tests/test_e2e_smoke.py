"""E2E smoke test for the MCP Gcore server."""

import pytest
from unittest.mock import Mock, patch
from typing import Any

from gcore import Gcore
from gcore_mcp_server.core.inspection import (
    inspect_sdk_methods,
    iter_sdk_methods,
    get_all_resources,
    clear_inspection_cache,
)
from gcore_mcp_server.core.schema import normalize_sdk_type_for_mcp
from gcore_mcp_server.config.settings import generate_short_tool_name
from gcore_mcp_server.server import make_wrapper
from fastmcp.tools.tool import Tool


class TestE2ESmoke:
    """E2E smoke tests for the entire MCP Gcore server functionality."""

    def setup_method(self):
        """Set up each test by clearing the inspection cache."""
        clear_inspection_cache()

    def test_gcore_import_and_basic_structure(self):
        """Test that Gcore can be imported and has expected basic structure."""
        # This should not raise any exceptions
        client = Gcore(api_key="empty")

        # Verify basic structure exists
        assert hasattr(client, "cloud"), "Gcore client should have 'cloud' attribute"
        assert client.cloud is not None, "Gcore client.cloud should not be None"

        # Verify we can access the cloud service without exceptions
        cloud_service = client.cloud
        assert cloud_service is not None

    @patch("inspect.getmodule")
    @patch("inspect.getmembers")
    def test_inspect_sdk_methods_traversal_no_exceptions(
        self, mock_getmembers: Mock, mock_getmodule: Mock
    ):
        """Test that inspect_sdk_methods can traverse the entire SDK without raising exceptions."""
        # Set up mock module
        mock_module = Mock()
        mock_module.__name__ = "gcore.something"
        mock_getmodule.return_value = mock_module

        # Create a mock method with proper signature
        def mock_method(param1: str, param2: int = 10) -> dict[str, Any]:
            """A sample method."""
            return {}

        # Set up mock cloud service with a resource that has methods
        mock_resource = Mock()
        mock_getmembers.side_effect = [
            [("mock_resource", mock_resource)],  # For cloud service attributes
            [("sample_method", mock_method)],  # For the resource's methods
            [],  # For the resource's attributes (for recursion)
            [],  # For the cloud service's own methods
            [],  # Final empty call
        ]

        # Mock client
        client = Mock(spec=Gcore)
        client.cloud = Mock()

        try:
            result = inspect_sdk_methods(client)
            assert isinstance(result, dict), "inspect_sdk_methods should return a dict"

            # Verify structure contains expected keys
            for resource_path, methods in result.items():
                assert isinstance(resource_path, str), "Resource path should be string"
                assert isinstance(methods, dict), "Methods should be dict"

                for method_name, method_info in methods.items():
                    assert isinstance(method_name, str), "Method name should be string"
                    assert isinstance(method_info, dict), "Method info should be dict"

                    # Verify expected keys in method info
                    expected_keys = {
                        "signature",
                        "docstring",
                        "param_types",
                        "return_type",
                        "method_obj",
                    }
                    assert all(key in method_info for key in expected_keys), (
                        f"Method info missing keys: {expected_keys - method_info.keys()}"
                    )

        except Exception as e:
            pytest.fail(f"inspect_sdk_methods raised an exception: {e}")

    @patch("inspect.getmodule")
    @patch("inspect.getmembers")
    def test_iter_sdk_methods_no_exceptions(
        self, mock_getmembers: Mock, mock_getmodule: Mock
    ):
        """Test that iter_sdk_methods can iterate through all methods without exceptions."""
        # Set up mock module
        mock_module = Mock()
        mock_module.__name__ = "gcore.something"
        mock_getmodule.return_value = mock_module

        # Create a mock method with proper signature
        def mock_method(param1: str, param2: int = 10) -> dict[str, Any]:
            """A sample method."""
            return {}

        # Set up mock cloud service with a resource that has methods
        mock_resource = Mock()
        mock_getmembers.side_effect = [
            [("mock_resource", mock_resource)],  # For cloud service attributes
            [("sample_method", mock_method)],  # For the resource's methods
            [],  # For the resource's attributes (for recursion)
            [],  # For the cloud service's own methods
            [],  # Final empty call
        ]

        # Mock client
        client = Mock(spec=Gcore)
        client.cloud = Mock()

        try:
            methods = list(iter_sdk_methods(client))
            assert isinstance(methods, list), "iter_sdk_methods should return a list"

            # Verify each item is a tuple with (name, callable)
            for full_name, method_obj in methods:
                assert isinstance(full_name, str), "Full name should be string"
                assert callable(method_obj), "Method object should be callable"
                assert "." in full_name, (
                    "Full name should contain dots (resource.method format)"
                )

        except Exception as e:
            pytest.fail(f"iter_sdk_methods raised an exception: {e}")

    @patch("inspect.getmodule")
    @patch("inspect.getmembers")
    def test_get_all_resources_no_exceptions(
        self, mock_getmembers: Mock, mock_getmodule: Mock
    ):
        """Test that get_all_resources returns resource paths without exceptions."""
        # Set up mock module
        mock_module = Mock()
        mock_module.__name__ = "gcore.something"
        mock_getmodule.return_value = mock_module

        # Set up mock cloud service
        mock_resource = Mock()
        # Provide enough side effects for all the calls
        mock_getmembers.side_effect = [
            [("mock_resource", mock_resource)],  # For cloud service
            [],  # For the resource (no methods)
            [],  # For attr inspection
            [],  # For any additional calls
        ]

        # Mock client
        client = Mock(spec=Gcore)
        client.cloud = Mock()

        try:
            resources = get_all_resources(client)
            assert isinstance(resources, list), "get_all_resources should return a list"

            # Verify each resource is a string
            for resource in resources:
                assert isinstance(resource, str), "Each resource should be a string"

        except Exception as e:
            pytest.fail(f"get_all_resources raised an exception: {e}")

    def test_normalize_sdk_type_for_mcp_no_exceptions(self):
        """Test that normalize_sdk_type_for_mcp handles various types without exceptions."""
        from gcore import NotGiven, Omit
        from typing import Union, Iterable

        test_types = [
            str,
            int,
            bool,
            float,
            list[str],
            dict[str, int],
            Any,
            Union[str, NotGiven],
            Union[int, Omit],
            Iterable[str],
        ]

        for test_type in test_types:
            try:
                result = normalize_sdk_type_for_mcp(test_type)
                # Should return some type without raising
                assert result is not None
            except Exception as e:
                pytest.fail(
                    f"normalize_sdk_type_for_mcp raised exception for {test_type}: {e}"
                )

    def test_generate_short_tool_name_no_exceptions(self):
        """Test that generate_short_tool_name handles various tool names without exceptions."""
        test_names = [
            "cloud.instances.create",
            "cloud.networks.subnets.list",
            "cloud.load_balancers.listeners.delete",
            "very.long.tool.name.with.many.segments.that.should.be.shortened",
        ]

        for test_name in test_names:
            try:
                result = generate_short_tool_name(test_name)
                assert isinstance(result, str), (
                    f"Result should be string for {test_name}"
                )
                assert len(result) <= 60, (
                    f"Result should be ≤60 chars for {test_name}, got {len(result)}"
                )

            except Exception as e:
                pytest.fail(
                    f"generate_short_tool_name raised exception for {test_name}: {e}"
                )

    def test_full_e2e_integration_smoke(self):
        """Full integration test from SDK to tool generation (smoke test)."""
        try:
            # Test basic Gcore client instantiation
            client = Gcore(api_key="test-key")
            assert client is not None, "Client should be created"

            # Clear cache for consistent test
            clear_inspection_cache()

            # Test resource listing
            resources = get_all_resources(client)
            assert isinstance(resources, list), "get_all_resources should return list"

            # Test SDK methods inspection
            methods_dict = inspect_sdk_methods(client)
            assert isinstance(methods_dict, dict), (
                "inspect_sdk_methods should return dict"
            )

            # Test SDK methods iteration (with limited scope)
            methods_list = list(iter_sdk_methods(client))
            assert isinstance(methods_list, list), "iter_sdk_methods should return list"

            # Test tool name shortening for a few methods
            for full_name, method_obj in methods_list[:5]:  # Test first 5 methods
                short_name = generate_short_tool_name(full_name)
                assert isinstance(short_name, str), "Short name should be string"
                assert callable(method_obj), "Method should be callable"

        except Exception as e:
            pytest.fail(f"Full E2E integration test failed: {e}")

    def test_caching_behavior_no_exceptions(self):
        """Test that caching works correctly and doesn't introduce errors."""
        try:
            client = Gcore(api_key="test-key")

            # Clear cache and get initial result
            clear_inspection_cache()

            # First call should populate cache
            result1 = inspect_sdk_methods(client)
            assert isinstance(result1, dict), "First call should return dict"

            # Second call should use cache (same result)
            result2 = inspect_sdk_methods(client)
            assert isinstance(result2, dict), "Second call should return dict"
            assert result1 is result2, "Second call should return same object (cached)"

            # Clear cache and verify new result is created
            clear_inspection_cache()

            # Third call should create new result
            result3 = inspect_sdk_methods(client)
            assert isinstance(result3, dict), "Third call should return dict"
            # Note: We don't assert it's different because the content should be the same,
            # but it should be a new object

        except Exception as e:
            pytest.fail(f"Caching behavior test failed: {e}")

    def test_cost_reports_schema_generation(self):
        """Test that cloud.cost_reports.get_aggregated generates correct array schema."""
        client = Gcore(api_key="test-key")

        # Find the cost_reports.get_aggregated method
        method = None
        for full_name, sdk_method in iter_sdk_methods(client):
            if (
                "cost_reports.get_aggregated" in full_name
                and "monthly" not in full_name
            ):
                method = sdk_method
                break

        assert method is not None, "cloud.cost_reports.get_aggregated not found"

        # Create wrapper and check annotations
        wrapper = make_wrapper(
            method, "cloud.cost_reports.get_aggregated", False, False
        )

        # Check that wrapper has proper type annotations
        annotations = wrapper.__annotations__
        assert "projects" in annotations
        assert "time_from" in annotations
        assert "time_to" in annotations

        # Create FastMCP tool and check schema
        tool = Tool.from_function(wrapper, name="test_cost_reports", description="Test")
        mcp_tool = tool.to_mcp_tool()
        schema = mcp_tool.model_dump()

        # Verify projects parameter schema
        projects_schema = schema["inputSchema"]["properties"]["projects"]

        # Should be anyOf with array and null (optional array)
        assert "anyOf" in projects_schema, (
            f"Expected anyOf in projects schema, got: {projects_schema}"
        )

        # Find the array type in anyOf
        array_schemas = [
            s for s in projects_schema["anyOf"] if s.get("type") == "array"
        ]
        assert len(array_schemas) >= 1, (
            f"Expected at least one array schema, got: {projects_schema}"
        )

        # Check array items are integers
        array_schema = array_schemas[0]
        assert "items" in array_schema, (
            f"Expected items in array schema, got: {array_schema}"
        )
        assert array_schema["items"]["type"] == "integer", (
            f"Expected integer items, got: {array_schema['items']}"
        )

    def test_wrapper_preserves_array_types(self):
        """Test that wrapper properly preserves array parameter types."""
        from typing import List, Union
        from gcore import Omit

        # Create a mock method with array parameter
        def mock_method(projects: Union[List[int], Omit] = Omit()) -> dict:
            """Mock method for testing."""
            return {"projects": projects}

        # Add type hints
        mock_method.__annotations__ = {
            "projects": Union[List[int], Omit],
            "return": dict,
        }

        # Create wrapper
        wrapper = make_wrapper(mock_method, "test.mock_method", False, False)

        # Check wrapper annotations
        annotations = wrapper.__annotations__
        assert "projects" in annotations

        # projects should be List[int] | None after normalization
        from typing import get_origin, get_args
        import types

        projects_type = annotations["projects"]
        # Handle both Union and UnionType (T | U syntax)
        assert get_origin(projects_type) in (Union, types.UnionType)

        # Should have List[int] and None
        args = get_args(projects_type)
        assert type(None) in args
        list_args = [arg for arg in args if arg is not type(None)]
        assert len(list_args) == 1
        assert get_origin(list_args[0]) is list


class TestK8sToolsetE2E:
    """E2E smoke tests for the Kubernetes (k8s) toolset."""

    def setup_method(self):
        """Set up each test by clearing the inspection cache."""
        clear_inspection_cache()

    def test_k8s_toolset_exists(self):
        """Test that the k8s toolset is defined and contains expected tools."""
        from gcore_mcp_server.config.toolsets import TOOLSETS, get_raw_toolsets

        # Verify k8s toolset exists
        assert "k8s" in TOOLSETS, "k8s toolset should be defined in TOOLSETS"

        # Get raw (unshortened) toolset
        raw_toolsets = get_raw_toolsets()
        assert "k8s" in raw_toolsets, "k8s should be in raw toolsets"

        k8s_tools = raw_toolsets["k8s"]

        # Verify essential k8s methods are present
        expected_methods = [
            "cloud.k8s.clusters.create",
            "cloud.k8s.clusters.list",
            "cloud.k8s.clusters.get",
            "cloud.k8s.clusters.delete",
            "cloud.k8s.clusters.get_kubeconfig",
            "cloud.k8s.clusters.pools.create",
            "cloud.k8s.clusters.pools.list",
            "cloud.k8s.flavors.list",
        ]

        for method in expected_methods:
            assert method in k8s_tools, f"Expected {method} in k8s toolset"

    def test_k8s_methods_discoverable_in_sdk(self):
        """Test that k8s methods can be discovered from the Gcore SDK."""
        client = Gcore(api_key="test-key")

        # Verify k8s resource exists in SDK
        assert hasattr(client.cloud, "k8s"), "Gcore SDK should have cloud.k8s resource"

        k8s = client.cloud.k8s
        assert k8s is not None, "k8s resource should not be None"

        # Verify clusters sub-resource exists
        assert hasattr(k8s, "clusters"), "k8s should have clusters sub-resource"
        assert hasattr(k8s, "flavors"), "k8s should have flavors sub-resource"

        clusters = k8s.clusters
        assert clusters is not None, "clusters resource should not be None"

        # Verify key methods exist on clusters
        expected_cluster_methods = [
            "create",
            "list",
            "get",
            "delete",
            "update",
            "upgrade",
            "get_kubeconfig",
            "get_certificate",
        ]

        for method_name in expected_cluster_methods:
            assert hasattr(clusters, method_name), (
                f"clusters should have {method_name} method"
            )
            assert callable(getattr(clusters, method_name)), (
                f"clusters.{method_name} should be callable"
            )

        # Verify pools sub-resource exists
        assert hasattr(clusters, "pools"), "clusters should have pools sub-resource"

        pools = clusters.pools
        expected_pool_methods = ["create", "list", "get", "delete", "update", "resize"]

        for method_name in expected_pool_methods:
            assert hasattr(pools, method_name), f"pools should have {method_name} method"
            assert callable(getattr(pools, method_name)), (
                f"pools.{method_name} should be callable"
            )

    def test_k8s_methods_in_iter_sdk_methods(self):
        """Test that k8s methods are included in iter_sdk_methods output."""
        client = Gcore(api_key="test-key")

        methods = list(iter_sdk_methods(client))
        method_names = [name for name, _ in methods]

        # Verify some k8s methods are discovered
        k8s_methods = [name for name in method_names if "k8s" in name]
        assert len(k8s_methods) > 0, "Should discover at least some k8s methods"

        # Verify key methods are present
        assert any("k8s.clusters.create" in name for name in k8s_methods), (
            "Should find k8s.clusters.create"
        )
        assert any("k8s.clusters.list" in name for name in k8s_methods), (
            "Should find k8s.clusters.list"
        )
        assert any("k8s.flavors.list" in name for name in k8s_methods), (
            "Should find k8s.flavors.list"
        )

    def test_k8s_wrapper_generation(self):
        """Test that wrappers can be generated for k8s methods."""
        client = Gcore(api_key="test-key")

        # Find k8s.clusters.list method
        method = None
        full_name = None
        for name, sdk_method in iter_sdk_methods(client):
            if "k8s.clusters.list" in name and "pools" not in name:
                method = sdk_method
                full_name = name
                break

        assert method is not None, "Should find k8s.clusters.list method"
        assert full_name is not None, "Should have full method name"

        # Create wrapper
        wrapper = make_wrapper(method, full_name, False, False)
        assert wrapper is not None, "Wrapper should be created"
        assert callable(wrapper), "Wrapper should be callable"

        # Wrapper should have annotations
        assert hasattr(wrapper, "__annotations__"), "Wrapper should have annotations"

    def test_k8s_clusters_create_schema(self):
        """Test that k8s.clusters.create generates proper schema."""
        client = Gcore(api_key="test-key")

        # Find k8s.clusters.create method
        method = None
        for name, sdk_method in iter_sdk_methods(client):
            if "k8s.clusters.create" in name and "pools" not in name:
                method = sdk_method
                break

        assert method is not None, "Should find k8s.clusters.create method"

        # Create wrapper
        wrapper = make_wrapper(method, "cloud.k8s.clusters.create", False, False)

        # Check annotations for expected parameters
        annotations = wrapper.__annotations__

        # Key parameters that should be present
        expected_params = ["name", "version", "keypair"]
        for param in expected_params:
            assert param in annotations, (
                f"Expected {param} in k8s.clusters.create annotations"
            )

        # Create FastMCP tool and check it doesn't raise
        tool = Tool.from_function(
            wrapper, name="test_k8s_create", description="Test k8s create"
        )
        mcp_tool = tool.to_mcp_tool()
        schema = mcp_tool.model_dump()

        # Basic schema validation
        assert "inputSchema" in schema, "Tool should have inputSchema"
        assert "properties" in schema["inputSchema"], "Schema should have properties"

    def test_k8s_get_kubeconfig_schema(self):
        """Test that k8s.clusters.get_kubeconfig generates proper schema."""
        client = Gcore(api_key="test-key")

        # Find get_kubeconfig method
        method = None
        for name, sdk_method in iter_sdk_methods(client):
            if "get_kubeconfig" in name:
                method = sdk_method
                break

        assert method is not None, "Should find get_kubeconfig method"

        # Create wrapper
        wrapper = make_wrapper(
            method, "cloud.k8s.clusters.get_kubeconfig", False, False
        )

        # Check annotations - should require cluster_name
        annotations = wrapper.__annotations__
        assert "cluster_name" in annotations, (
            "get_kubeconfig should require cluster_name"
        )

    def test_k8s_pools_methods_discoverable(self):
        """Test that k8s pool management methods are discoverable."""
        client = Gcore(api_key="test-key")

        methods = list(iter_sdk_methods(client))
        method_names = [name for name, _ in methods]

        # Find pool-related methods
        pool_methods = [name for name in method_names if "k8s" in name and "pools" in name]
        assert len(pool_methods) > 0, "Should discover k8s pool methods"

        # Key pool methods should be present
        assert any("pools.create" in name for name in pool_methods), (
            "Should find pools.create"
        )
        assert any("pools.list" in name for name in pool_methods), (
            "Should find pools.list"
        )
        assert any("pools.delete" in name for name in pool_methods), (
            "Should find pools.delete"
        )

    def test_k8s_in_cleanup_toolset(self):
        """Test that k8s delete methods are included in cleanup toolset."""
        from gcore_mcp_server.config.toolsets import get_raw_toolsets

        raw_toolsets = get_raw_toolsets()
        cleanup_tools = raw_toolsets.get("cleanup", [])

        assert "cloud.k8s.clusters.delete" in cleanup_tools, (
            "k8s.clusters.delete should be in cleanup toolset"
        )
        assert "cloud.k8s.clusters.pools.delete" in cleanup_tools, (
            "k8s.clusters.pools.delete should be in cleanup toolset"
        )

    def test_k8s_in_list_toolset(self):
        """Test that k8s list methods are included in list toolset."""
        from gcore_mcp_server.config.toolsets import get_raw_toolsets

        raw_toolsets = get_raw_toolsets()
        list_tools = raw_toolsets.get("list", [])

        assert "cloud.k8s.clusters.list" in list_tools, (
            "k8s.clusters.list should be in list toolset"
        )
        assert "cloud.k8s.clusters.pools.list" in list_tools, (
            "k8s.clusters.pools.list should be in list toolset"
        )
        assert "cloud.k8s.flavors.list" in list_tools, (
            "k8s.flavors.list should be in list toolset"
        )

    def test_k8s_tool_name_shortening(self):
        """Test that k8s tool names are properly shortened."""
        test_names = [
            "cloud.k8s.clusters.create",
            "cloud.k8s.clusters.pools.list",
            "cloud.k8s.clusters.pools.nodes.list",
            "cloud.k8s.clusters.get_kubeconfig",
        ]

        for name in test_names:
            short_name = generate_short_tool_name(name)
            assert isinstance(short_name, str), f"Short name should be string for {name}"
            assert len(short_name) <= 60, (
                f"Short name should be ≤60 chars for {name}, got {len(short_name)}"
            )
            # Should still contain key identifiers
            assert "k8s" in short_name, f"Short name should contain 'k8s' for {name}"

