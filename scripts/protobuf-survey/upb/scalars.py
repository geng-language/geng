from google.protobuf import descriptor_pb2 as d, descriptor_pool, message_factory
T=d.FieldDescriptorProto
f=d.FileDescriptorProto(name="s.proto", package="s", syntax="proto3")
m=f.message_type.add(name="M")
types={"int32":T.TYPE_INT32,"uint32":T.TYPE_UINT32,"int64":T.TYPE_INT64,"uint64":T.TYPE_UINT64,"sint32":T.TYPE_SINT32,"sint64":T.TYPE_SINT64,"fixed32":T.TYPE_FIXED32,"fixed64":T.TYPE_FIXED64,"sfixed32":T.TYPE_SFIXED32,"sfixed64":T.TYPE_SFIXED64,"bool":T.TYPE_BOOL,"double":T.TYPE_DOUBLE,"float":T.TYPE_FLOAT,"string":T.TYPE_STRING}
for i,(n,t) in enumerate(types.items(),1): m.field.add(name=n,number=i,type=t,label=T.LABEL_OPTIONAL)
pool=descriptor_pool.DescriptorPool(); pool.Add(f)
M=message_factory.GetMessageClass(pool.FindMessageTypeByName("s.M"))
def payload(name,v):
    b=M(**{name:v}).SerializeToString(); i=list(types).index(name)+1
    tag=1 if i<16 else 2
    b=b[tag:]
    if name=="string": b=b[1:]
    return list(b)
rows=[("int32",0),("int32",1),("int32",127),("int32",128),("int32",150),("int32",300),("int32",2147483647),("int32",-1),("int32",-2147483648),("uint32",4294967295),("int64",9223372036854775807),("int64",-1),("uint64",18446744073709551615),("sint32",-1),("sint32",1),("sint32",-2),("sint32",2147483647),("sint32",-2147483648),("sint64",-1),("sint64",9223372036854775807),("sint64",-9223372036854775808),("fixed32",4294967295),("fixed64",72623859790382856),("sfixed32",-2),("sfixed64",-2),("bool",True),("double",1.0),("double",-0.0),("float",1.0),("string","testing"),("string","é")]
for n,v in rows: print(n, v, payload(n,v) if not (v == 0 and str(v)[0] != "-") else "(default, omitted in a message)")
