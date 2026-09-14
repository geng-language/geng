from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
T = descriptor_pb2.FieldDescriptorProto
fdp = descriptor_pb2.FileDescriptorProto(name="m.proto", package="m", syntax="proto3")
m = fdp.message_type.add(name="M")
e = m.nested_type.add(name="MEntry"); e.options.map_entry = True
e.field.add(name="key", number=1, type=T.TYPE_STRING, label=T.LABEL_OPTIONAL)
e.field.add(name="value", number=2, type=T.TYPE_INT32, label=T.LABEL_OPTIONAL)
m.field.add(name="m", number=1, type=T.TYPE_MESSAGE, type_name=".m.M.MEntry", label=T.LABEL_REPEATED)
m.field.add(name="r", number=2, type=T.TYPE_INT32, label=T.LABEL_REPEATED)
m.field.add(name="o", number=3, type=T.TYPE_INT32, label=T.LABEL_OPTIONAL, proto3_optional=True, oneof_index=0)
m.oneof_decl.add(name="_o")
pool = descriptor_pool.DescriptorPool(); pool.Add(fdp)
M = message_factory.GetMessageClass(pool.FindMessageTypeByName("m.M"))
x = M(); x.m[""] = 0
print("map {'':0}     ->", x.SerializeToString().hex())
x = M(); x.m["b"] = 1; x.m["a"] = 2
print("map {b:1,a:2}  ->", x.SerializeToString(deterministic=True).hex(), "(deterministic)")
x = M(); x.r.extend([])
print("repeated []    ->", x.SerializeToString().hex() or "(empty)")
x = M(); x.o = 0
print("optional o=0   ->", x.SerializeToString().hex())
# decode: map entry missing value, duplicate keys
y = M.FromString(bytes.fromhex("0a03 0a0161".replace(" ","")) + bytes.fromhex("0a05 0a0161 1007".replace(" ","")))
print("decode dup key ->", dict(y.m))
# wrong wire type for known field 2 (int32 as fixed32) -> unknown?
z = M.FromString(bytes.fromhex("1501000000"))
print("wrong wire     ->", list(z.r), z.SerializeToString().hex())
# 10th byte of a varint > 1
for h in ["18ffffffffffffffffff01", "18ffffffffffffffffff02", "18ffffffffffffffffffff01"]:
    try:
        w = M.FromString(bytes.fromhex(h)); print("varint", h, "->", w.o)
    except Exception as ex: print("varint", h, "-> error", type(ex).__name__)
