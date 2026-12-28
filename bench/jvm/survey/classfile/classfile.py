"""Writes Loop.class: static int count(int n){int a=0; while(n!=0){a+=n;n--;} return a;} + main, with no StackMapTable."""
import struct, sys
major, out = int(sys.argv[1]), sys.argv[2]
cp=[]; idx={}
def add(k,b):
    if (k,b) not in idx: cp.append(bytes([k])+b); idx[(k,b)]=len(cp)
    return idx[(k,b)]
u2=lambda n: struct.pack('>H',n); u4=lambda n: struct.pack('>I',n)
utf=lambda s: add(1,u2(len(s))+s.encode())
cls=lambda s: add(7,u2(utf(s)))
nt=lambda n,d: add(12,u2(utf(n))+u2(utf(d)))
fld=lambda c,n,d: add(9,u2(cls(c))+u2(nt(n,d)))
mth=lambda c,n,d: add(10,u2(cls(c))+u2(nt(n,d)))
def method(name,desc,stack,loc,code):
    body=u2(stack)+u2(loc)+u4(len(code))+code+u2(0)+u2(0)
    return u2(9)+u2(utf(name))+u2(utf(desc))+u2(1)+u2(utf('Code'))+u4(len(body))+body
# 0 iconst_0;1 istore_1;2 iload_0;3 ifeq->16;6 iload_1;7 iload_0;8 iadd;9 istore_1;10 iinc 0 -1;13 goto 2;16 iload_1;17 ireturn
count=bytes([3,60,26,0x99,0,13,27,26,0x60,60,0x84,0,0xff,0xa7,0xff,0xf5,27,0xac])
main=b'\xb2'+u2(fld('java/lang/System','out','Ljava/io/PrintStream;'))+b'\x10\x64\xb8'+u2(mth('Loop','count','(I)I'))+b'\xb6'+u2(mth('java/io/PrintStream','println','(I)V'))+b'\xb1'
ms=[method('count','(I)I',2,2,count),method('main','([Ljava/lang/String;)V',2,1,main)]
this,sup=cls('Loop'),cls('java/lang/Object')
open(out,'wb').write(u4(0xCAFEBABE)+u2(0)+u2(major)+u2(len(cp)+1)+b''.join(cp)+u2(0x31)+u2(this)+u2(sup)+u2(0)+u2(0)+u2(len(ms))+b''.join(ms)+u2(0))
