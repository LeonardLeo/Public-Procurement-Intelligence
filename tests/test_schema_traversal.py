import unittest
from procurement.schema_validation import validate_compiled

class SchemaTraversalTests(unittest.TestCase):
    def test_property_named_format(self):
        validate_compiled({"format":"pdf"},{"type":"object","properties":{"format":{"type":"string"}}})
    def test_annotation_is_not_schema(self):
        validate_compiled({},{"type":"object","default":{"$ref":"https://example.invalid","format":"arbitrary"}})
    def test_nested_remote_reference_rejected(self):
        with self.assertRaises(ValueError):
            validate_compiled({},{"type":"object","properties":{"x":{"items":{"$ref":"https://example.invalid"}}}})
    def test_nested_unknown_format_rejected(self):
        with self.assertRaises(ValueError):
            validate_compiled({},{"type":"object","dependencies":{"x":{"properties":{"y":{"format":"unknown-format"}}}}})
    def test_annotation_reference_cannot_bypass_schema_checks(self):
        with self.assertRaises(ValueError):
            validate_compiled({"x": "a"}, {"properties": {"x": {"$ref": "#/default"}}, "default": {"format": "unsupported"}})

    def test_local_reference_to_escaped_definition(self):
        schema = {"properties": {"x": {"$ref": "#/definitions/a~1b~0c"}}, "definitions": {"a/b~c": {"type": "integer"}}}
        validate_compiled({"x": 1}, schema)
        with self.assertRaises(ValueError):
            validate_compiled({"x": "1"}, schema)

    def test_bad_schema_normalized(self):
        with self.assertRaises(ValueError):
            validate_compiled({}, {"properties": []})

    def test_nested_alternate_dialect_rejected(self):
        with self.assertRaises(ValueError):
            validate_compiled({"x": 1}, {"properties": {"x": {"$schema": "https://json-schema.org/draft/2020-12/schema"}}})
