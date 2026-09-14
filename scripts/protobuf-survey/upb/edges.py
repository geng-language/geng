from google.protobuf import descriptor_pb2 as d, descriptor_pool, message_factory
# The one-time second opinion on corpus/accept/protobuf-edges (m1b-protobuf.md §Q14).
T=d.FieldDescriptorProto
f=d.FileDescriptorProto(name="edges.proto", package="edges", syntax="proto3")
lv=f.enum_type.add(name="Level"); lv.value.add(name="LEVEL_ZERO",number=0); lv.value.add(name="LEVEL_ONE",number=1)
e=f.message_type.add(name="Every")
def ent(name,kt,vt,vtn=None):
    m=e.nested_type.add(name=name); m.options.map_entry=True
    m.field.add(name="key",number=1,type=kt,label=T.LABEL_OPTIONAL)
    x=m.field.add(name="value",number=2,type=vt,label=T.LABEL_OPTIONAL)
    if vtn: x.type_name=vtn
ent("BySintEntry",T.TYPE_SINT32,T.TYPE_STRING); ent("ByUint64Entry",T.TYPE_UINT64,T.TYPE_BOOL)
ent("ByBoolEntry",T.TYPE_BOOL,T.TYPE_MESSAGE,".edges.Every"); ent("ByStringEntry",T.TYPE_STRING,T.TYPE_INT32)
e.oneof_decl.add(name="choice"); e.oneof_decl.add(name="_level")
F=lambda **kw: e.field.add(**kw)
R=T.LABEL_REPEATED; O=T.LABEL_OPTIONAL
F(name="f32s",number=1,type=T.TYPE_FIXED32,label=R)
F(name="doubles",number=2,type=T.TYPE_DOUBLE,label=R)
F(name="flags",number=3,type=T.TYPE_BOOL,label=R)
F(name="levels",number=4,type=T.TYPE_ENUM,type_name=".edges.Level",label=R)
F(name="zigzags",number=5,type=T.TYPE_SINT64,label=R)
F(name="by_sint",number=6,type=T.TYPE_MESSAGE,type_name=".edges.Every.BySintEntry",label=R)
F(name="by_uint64",number=7,type=T.TYPE_MESSAGE,type_name=".edges.Every.ByUint64Entry",label=R)
F(name="by_bool",number=8,type=T.TYPE_MESSAGE,type_name=".edges.Every.ByBoolEntry",label=R)
F(name="names",number=9,type=T.TYPE_STRING,label=R)
F(name="level",number=10,type=T.TYPE_ENUM,type_name=".edges.Level",label=O,oneof_index=1,proto3_optional=True)
F(name="next",number=11,type=T.TYPE_MESSAGE,type_name=".edges.Every",label=O)
F(name="f",number=12,type=T.TYPE_FLOAT,label=O)
F(name="by_string",number=13,type=T.TYPE_MESSAGE,type_name=".edges.Every.ByStringEntry",label=R)
F(name="child",number=14,type=T.TYPE_MESSAGE,type_name=".edges.Every",label=O,oneof_index=0)
F(name="number",number=15,type=T.TYPE_SINT32,label=O,oneof_index=0)
# one message per scalar, field 1, for the lone values
s=f.message_type.add(name="One")
for i,(n,t) in enumerate([("u64",T.TYPE_UINT64),("i64",T.TYPE_INT64),("s64",T.TYPE_SINT64),("u32",T.TYPE_UINT32),("f32",T.TYPE_FIXED32),("f64",T.TYPE_FIXED64),("sf32",T.TYPE_SFIXED32),("sf64",T.TYPE_SFIXED64),("b",T.TYPE_BOOL),("fl",T.TYPE_FLOAT),("st",T.TYPE_STRING),("i32",T.TYPE_INT32),("s32",T.TYPE_SINT32),("db",T.TYPE_DOUBLE),("by",T.TYPE_BYTES)]):
    s.field.add(name=n,number=i+1,type=t,label=O,oneof_index=i,proto3_optional=True); s.oneof_decl.add(name="_"+n)
pool=descriptor_pool.DescriptorPool(); pool.Add(f)
E=message_factory.GetMessageClass(pool.FindMessageTypeByName("edges.Every"))
One=message_factory.GetMessageClass(pool.FindMessageTypeByName("edges.One"))
L=lambda b: list(b)
def lone(**kw):
    b=One(**kw).SerializeToString(); k=b[0]>>3
    i=1
    while b[i-1]&0x80: i+=1
    return L(b[i:])
for name,kw in [("uint64 2^31",dict(u64=2**31)),("uint64 2^32",dict(u64=2**32)),("uint64 2^35",dict(u64=2**35)),("uint64 2^63",dict(u64=2**63)),("uint64 0x0123456789ABCDEF",dict(u64=0x0123456789ABCDEF)),
    ("int64 -2^31 - 1",dict(i64=-2**31-1)),("int64 2^32",dict(i64=2**32)),("sint64 2^31",dict(s64=2**31)),("sint64 -2^31 - 1",dict(s64=-2**31-1)),
    ("sint64 0x0123456789ABCDEF",dict(s64=0x0123456789ABCDEF)),("sint64 -0x0123456789ABCDEF",dict(s64=-0x0123456789ABCDEF)),("uint32 2^31",dict(u32=2**31)),
    ("fixed32 1",dict(f32=1)),("fixed64 0x0123456789ABCDEF",dict(f64=0x0123456789ABCDEF)),("sfixed32 -2^31",dict(sf32=-2**31)),("sfixed64 -2^63",dict(sf64=-2**63)),
    ("bool False",dict(b=False)),("float -0.0",dict(fl=-0.0))]:
    print(name, lone(**kw))
def rd(tag, b, attr):
    try: return getattr(One.FromString(bytes([tag]+b)), attr)
    except Exception as ex: return "refused"
print("string U+1D11E", One(st="\U0001D11E").SerializeToString()[2:].hex(), "string U+FEFF a", L(One(st="﻿a").SerializeToString()[2:]))
for name,tag,b,a in [("read uint64 2^32",8,[128,128,128,128,16],"u64"),("read uint64 2^35",8,[128,128,128,128,128,1],"u64"),("read uint64 2^63",8,[128]*9+[1],"u64"),
    ("read uint64 0x0123456789ABCDEF",8,[239,155,175,205,248,172,209,145,1],"u64"),("read int64 2^31",16,[128,128,128,128,8],"i64"),("read int64 -2^31 - 1",16,[255,255,255,255,247,255,255,255,255,1],"i64"),
    ("read sint64 -2^31 - 1",24,[129,128,128,128,16],"s64"),("read sint64 -0x0123456789ABCDEF",24,[221,183,222,154,241,217,162,163,2],"s64"),
    ("read int32 of 2^32 + 5",96,[133,128,128,128,16],"i32"),("read uint32 of 2^32 + 5",32,[133,128,128,128,16],"u32"),("read sint32 of 2^64 - 2",104,[254]+[255]*8+[1],"s32"),
    ("read bool 2",72,[2],"b"),("read fixed32 1",45,[1,0,0,0],"f32"),("read sfixed32 -2^31",61,[0,0,0,128],"sf32"),("read fixed64 0x0123456789ABCDEF",49,[239,205,171,137,103,69,35,1],"f64"),
    ("read string U+1D11E",90,[4,240,157,132,158],"st"),("read string U+FEFF a",90,[4,239,187,191,97],"st"),("read string U+FFFF",90,[3,239,191,191],"st"),
    ("a string holding a surrogate",90,[3,237,160,128],"st"),("a string with an overlong NUL",90,[2,192,128],"st"),("a string past U+10FFFF",90,[4,244,144,128,128],"st"),
    ("a double of seven bytes",113,[0]*7,"db"),("nine bytes that all say another follows",8,[255]*9,"u64")]:
    v=rd(tag,b,a); print(name, [ord(c) for c in v] if isinstance(v,str) and a=="st" and v!="refused" else v)
x=One.FromString(bytes([101,1,0,0,0])); print("float subnormal", L(x.SerializeToString()))
def dec(b):
    try: return E.FromString(bytes(b))
    except Exception: return None
def acc(b): return "accepted" if dec(b) is not None else "refused"
def rw(b):
    m=dec(b); return None if m is None else L(m.SerializeToString(deterministic=True))
def canon(b):
    m=dec(b)
    return "refused" if m is None or L(m.SerializeToString(deterministic=True))!=b else "reserializes equal"
print("packed fixed32", list(dec([10,8,1,0,0,0,255,255,255,255]).f32s))
print("packed fixed32 of six bytes", acc([10,6,1,0,0,0,2,0]))
print("double alone then packed", list(dec([17,0,0,0,0,0,0,240,63,18,8,0,0,0,0,0,0,0,64]).doubles))
print("packed bools", list(dec([26,3,1,0,2]).flags))
print("packed enums", list(dec([34,2,1,7]).levels), canon([34,2,1,7]))
m=E(zigzags=[2**31,-2**31-1]); print("packed sint64", L(m.SerializeToString()), list(dec(L(m.SerializeToString())).zigzags))
print("packed varint past length", acc([42,1,172,2]), "packed cut", acc([10,8,1,0,0,0]))
print("repeated string as varint", rw([72,1]), list(dec([72,1]).names))
print("empty strings", L(E(names=["",""]).SerializeToString()))
m=E(); m.by_sint[1]="b"; m.by_sint[-1]="a"; print("by_sint", L(m.SerializeToString(deterministic=True)))
m=E(); m.by_uint64[2**63]=False; m.by_uint64[1]=True; print("by_uint64", L(m.SerializeToString(deterministic=True)))
m=E(); m.by_bool[False].SetInParent(); print("by_bool", L(m.SerializeToString(deterministic=True)), dict(dec([66,4,8,0,18,0]).by_bool).keys())
m=E(); m.by_string["\U0001F600"]=2; m.by_string["｡"]=1; print("by_string", L(m.SerializeToString(deterministic=True)))
print("canonical that order", canon([106,7,10,3,239,189,161,16,1,106,8,10,4,240,159,152,128,16,2]), "utf16 order", canon([106,8,10,4,240,159,152,128,16,2,106,7,10,3,239,189,161,16,1]))
print("entry unknown", dict(dec([106,5,10,1,97,24,1]).by_string), canon([106,5,10,1,97,24,1]))
print("entry key twice", dict(dec([106,8,10,1,97,10,1,98,16,1]).by_string))
m=dec([66,6,8,1,18,2,120,2,66,7,8,1,18,3,74,1,120]); v=m.by_bool[True]; print("two entries", list(v.names), v.WhichOneof("choice"))
m=dec([66,11,8,1,18,2,120,2,18,3,74,1,120]); v=m.by_bool[True]; print("value twice", list(v.names), v.WhichOneof("choice"), v.number)
print("sub longer", acc([90,2,90,5,101,0,0,128,63]), "outer right", acc([90,7,90,5,101,0,0,128,63]), "group past sub", acc([90,2,195,12,196,12]))
print("group in group", rw([195,12,203,12,8,1,204,12,196,12]), "never closed", acc([195,12,8,1]), "inner closed outer", acc([195,12,203,12,196,12,196,12]))
print("unknown fixed64 etc", rw([161,6,1,2,3,4,5,6,7,8,170,6,0,176,6]+[255]*9+[1]))
print("largest field", rw([248,255,255,255,15,1]), "past largest", acc([128,128,128,128,16,1]))
print("tag in two bytes", acc([138,0,4,1,0,0,0]), canon([138,0,4,1,0,0,0]))
m=E(); m.next.names.append("x"*130); b=L(m.SerializeToString()); print("long", b[:6], len(b))
m=E(); cur=m
for _ in range(99): cur=cur.next
cur.SetInParent(); b=m.SerializeToString(); print("100 deep", len(b), acc(L(b)))
m=E(); cur=m
for _ in range(100): cur=cur.next
cur.SetInParent(); b=m.SerializeToString(); print("101 deep", len(b), acc(L(b)))
print("next twice", list(dec([90,6,10,4,1,0,0,0,90,6,10,4,2,0,0,0]).next.f32s), rw([90,3,160,6,5,90,3,160,6,6]))
m=dec([114,2,120,2,114,3,74,1,120]); print("oneof twice", list(m.child.names), m.child.WhichOneof("choice"))
m=dec([114,3,74,1,120,120,2,114,2,120,4]); print("oneof switch", list(m.child.names), m.child.WhichOneof("choice"), m.child.number)
print("optional level zero", L(E(level=0).SerializeToString()), canon([80,0]), "level 9", dec([80,9]).level)
print("f -0.0", L(E(f=-0.0).SerializeToString()))
print("canon next empty", canon([90,0]), "unknown in next", canon([90,3,160,6,5]), "double unpacked", canon([17,0,0,0,0,0,0,240,63]), "oneof default", canon([120,0]))
