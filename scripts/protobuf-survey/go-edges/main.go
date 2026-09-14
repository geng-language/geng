package main

// `docs/m1b-protobuf.md` §Q14: Go's protobuf on the two rows of
// corpus/accept/protobuf-edges where Python's upb differed from the corpus --
// the order of uint64 map keys, and a map entry holding an unknown field --
// and the string key order upb agreed on. `go run .`
import (
	"fmt"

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
	ty := func(t descriptorpb.FieldDescriptorProto_Type) *descriptorpb.FieldDescriptorProto_Type { return &t }
	entry := func(name string, k, v descriptorpb.FieldDescriptorProto_Type) *descriptorpb.DescriptorProto {
		return &descriptorpb.DescriptorProto{Name: s(name), Options: &descriptorpb.MessageOptions{MapEntry: b(true)},
			Field: []*descriptorpb.FieldDescriptorProto{
				{Name: s("key"), JsonName: s("key"), Number: n(1), Type: ty(k), Label: &opt},
				{Name: s("value"), JsonName: s("value"), Number: n(2), Type: ty(v), Label: &opt}}}
	}
	fdp := &descriptorpb.FileDescriptorProto{Name: s("e.proto"), Package: s("e"), Syntax: s("proto3"),
		MessageType: []*descriptorpb.DescriptorProto{{Name: s("Every"),
			NestedType: []*descriptorpb.DescriptorProto{
				entry("ByUint64Entry", descriptorpb.FieldDescriptorProto_TYPE_UINT64, descriptorpb.FieldDescriptorProto_TYPE_BOOL),
				entry("ByStringEntry", descriptorpb.FieldDescriptorProto_TYPE_STRING, descriptorpb.FieldDescriptorProto_TYPE_INT32)},
			Field: []*descriptorpb.FieldDescriptorProto{
				{Name: s("by_uint64"), JsonName: s("byUint64"), Number: n(7), Type: ty(descriptorpb.FieldDescriptorProto_TYPE_MESSAGE), TypeName: s(".e.Every.ByUint64Entry"), Label: &rep},
				{Name: s("by_string"), JsonName: s("byString"), Number: n(13), Type: ty(descriptorpb.FieldDescriptorProto_TYPE_MESSAGE), TypeName: s(".e.Every.ByStringEntry"), Label: &rep}}}}}
	fd, err := protodesc.NewFile(fdp, nil)
	if err != nil {
		panic(err)
	}
	md := fd.Messages().Get(0)
	det := proto.MarshalOptions{Deterministic: true}

	m := dynamicpb.NewMessage(md)
	u := m.Mutable(md.Fields().ByName("by_uint64")).Map()
	u.Set(protoreflect.ValueOfUint64(1<<63).MapKey(), protoreflect.ValueOfBool(false))
	u.Set(protoreflect.ValueOfUint64(1).MapKey(), protoreflect.ValueOfBool(true))
	out, _ := det.Marshal(m)
	fmt.Printf("map<uint64, bool> {2^63: false, 1: true} -> %v\n", out)

	m = dynamicpb.NewMessage(md)
	st := m.Mutable(md.Fields().ByName("by_string")).Map()
	st.Set(protoreflect.ValueOfString("\U0001F600").MapKey(), protoreflect.ValueOfInt32(2))
	st.Set(protoreflect.ValueOfString("｡").MapKey(), protoreflect.ValueOfInt32(1))
	out, _ = det.Marshal(m)
	fmt.Printf("map<string, int32> {U+1F600: 2, U+FF61: 1} -> %v\n", out)

	raw := []byte{106, 5, 10, 1, 97, 24, 1}
	w := dynamicpb.NewMessage(md)
	err = proto.Unmarshal(raw, w)
	re, _ := det.Marshal(w)
	fmt.Printf("%v -> err=%v by_string=%v unknown=%v reencoded=%v\n", raw, err, w.Get(md.Fields().ByName("by_string")), []byte(w.GetUnknown()), re)
}
