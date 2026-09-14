from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
fdp = descriptor_pb2.FileDescriptorProto(name="z.proto", package="z", syntax="proto3")
m = fdp.message_type.add(name="M")
T = descriptor_pb2.FieldDescriptorProto
for i,(n,t) in enumerate([("d",T.TYPE_DOUBLE),("f",T.TYPE_FLOAT)],1):
    m.field.add(name=n, number=i, type=t, label=T.LABEL_OPTIONAL)
pool = descriptor_pool.DescriptorPool(); pool.Add(fdp)
M = message_factory.GetMessageClass(pool.FindMessageTypeByName("z.M"))
for label, kw in [("d = -0.0", dict(d=-0.0)), ("f = -0.0", dict(f=-0.0)), ("d = 0.0", dict(d=0.0)), ("d = nan", dict(d=float("nan")))]:
    print(f"{label:10} -> {M(**kw).SerializeToString().hex() or '(empty)'}")
