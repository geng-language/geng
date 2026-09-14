package main

// `docs/m1b-protobuf.md` §Q12, §Q13: Go's protobuf on an implicit-presence
// `-0.0`, a map entry holding defaults, a tenth varint byte above 1, and a known
// field with the wrong wire type. `go run .`; `../upb/run.sh` is Python's half.
import (
	"encoding/hex"
	"fmt"
	"math"

	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/reflect/protodesc"
	"google.golang.org/protobuf/reflect/protoreflect"
	"google.golang.org/protobuf/types/descriptorpb"
	"google.golang.org/protobuf/types/dynamicpb"
)

func main() {
	s := func(x string) *string { return &x }
	n := func(x int32) *int32 { return &x }
	b := func(x bool) *bool { return &x }
	opt := descriptorpb.FieldDescriptorProto_LABEL_OPTIONAL
	rep := descriptorpb.FieldDescriptorProto_LABEL_REPEATED
	tstr := descriptorpb.FieldDescriptorProto_TYPE_STRING
	ti := descriptorpb.FieldDescriptorProto_TYPE_INT32
	tm := descriptorpb.FieldDescriptorProto_TYPE_MESSAGE
	td := descriptorpb.FieldDescriptorProto_TYPE_DOUBLE
	tf := descriptorpb.FieldDescriptorProto_TYPE_FLOAT
	fdp := &descriptorpb.FileDescriptorProto{Name: s("m.proto"), Package: s("m"), Syntax: s("proto3"),
		MessageType: []*descriptorpb.DescriptorProto{{Name: s("M"),
			NestedType: []*descriptorpb.DescriptorProto{{Name: s("MEntry"), Options: &descriptorpb.MessageOptions{MapEntry: b(true)},
				Field: []*descriptorpb.FieldDescriptorProto{
					{Name: s("key"), JsonName: s("key"), Number: n(1), Type: &tstr, Label: &opt},
					{Name: s("value"), JsonName: s("value"), Number: n(2), Type: &ti, Label: &opt}}}},
			Field: []*descriptorpb.FieldDescriptorProto{
				{Name: s("m"), JsonName: s("m"), Number: n(1), Type: &tm, TypeName: s(".m.M.MEntry"), Label: &rep},
				{Name: s("o"), JsonName: s("o"), Number: n(3), Type: &ti, Label: &opt},
				{Name: s("d"), JsonName: s("d"), Number: n(4), Type: &td, Label: &opt},
				{Name: s("f"), JsonName: s("f"), Number: n(5), Type: &tf, Label: &opt}}}}}
	fd, err := protodesc.NewFile(fdp, nil)
	if err != nil { panic(err) }
	md := fd.Messages().Get(0)
	m := dynamicpb.NewMessage(md)
	mp := m.Mutable(md.Fields().ByName("m")).Map()
	mp.Set(dynamicpb.NewMessage(md).Descriptor().Fields().ByName("m").MapKey().Default().MapKey(), md.Fields().ByName("m").MapValue().Default())
	out, _ := proto.Marshal(m)
	fmt.Printf("map {'':0}  -> %x\n", out)
	for _, c := range []struct {
		l string
		v protoreflect.Value
		f string
	}{
		{"d = -0.0", protoreflect.ValueOfFloat64(math.Copysign(0, -1)), "d"},
		{"f = -0.0", protoreflect.ValueOfFloat32(float32(math.Copysign(0, -1))), "f"},
		{"d = 0.0", protoreflect.ValueOfFloat64(0), "d"},
	} {
		z := dynamicpb.NewMessage(md)
		z.Set(md.Fields().ByName(protoreflect.Name(c.f)), c.v)
		b, _ := proto.Marshal(z)
		fmt.Printf("%-10s -> %x\n", c.l, b)
	}
	for _, h := range []string{"18ffffffffffffffffff01", "18ffffffffffffffffff02", "1501000000"} {
		raw, _ := hex.DecodeString(h)
		w := dynamicpb.NewMessage(md)
		err := proto.Unmarshal(raw, w)
		re, _ := proto.Marshal(w)
		fmt.Printf("%s -> err=%v o=%v reencoded=%x\n", h, err, w.Get(md.Fields().ByName("o")), re)
	}
}
