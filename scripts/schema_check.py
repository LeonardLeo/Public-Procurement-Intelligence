"""Exercise local compiled output validation."""
from procurement.schema_validation import validate_compiled
def main():
    schema={"type":"object","required":["id","date","value"],"properties":{"id":{"type":"string","minLength":1},"date":{"type":"string","format":"date-time"},"value":{"$ref":"#/definitions/Value"}},"definitions":{"Value":{"type":"number","minimum":0}}}
    record={"id":"fixture","date":"2024-01-01T00:00:00Z","value":10}
    validate_compiled(record,schema)
    for bad in ({**record,"value":-1},{**record,"date":"not-a-date"},{"id":"fixture","value":1}):
        try:validate_compiled(bad,schema)
        except ValueError:pass
        else:raise AssertionError("Invalid compiled output accepted")
    try:validate_compiled(record,{"$ref":"https://example.invalid/schema.json"})
    except ValueError:pass
    else:raise AssertionError("Remote reference accepted")
    try:validate_compiled(record,{"type":"object","format":"unrecognised-test-format"})
    except ValueError:pass
    else:raise AssertionError("Unsupported format silently accepted")
    print("Local Draft 4 validation: six checks passed")
if __name__=="__main__":main()
