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
