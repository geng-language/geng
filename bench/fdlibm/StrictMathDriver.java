// §FD2: the oracle. JDK 21's StrictMath is fdlibm by specification; runtimes.sh
// holds it to the C first.
import java.io.*;
public class StrictMathDriver { public static void main(String[] a) throws Exception {
  BufferedReader r=new BufferedReader(new InputStreamReader(System.in)); PrintWriter o=new PrintWriter(new BufferedWriter(new OutputStreamWriter(System.out)));
  String fn=a[0], l; while((l=r.readLine())!=null){ String[] p=l.trim().split(" ");
    double x=Double.longBitsToDouble(Long.parseUnsignedLong(p[0],16)), res;
    double y= p.length>1?Double.longBitsToDouble(Long.parseUnsignedLong(p[1],16)):0;
    switch(fn){case "pow":res=StrictMath.pow(x,y);break;case "atan2":res=StrictMath.atan2(x,y);break;case "sin":res=StrictMath.sin(x);break;case "cos":res=StrictMath.cos(x);break;
    case "tan":res=StrictMath.tan(x);break;case "atan":res=StrictMath.atan(x);break;case "asin":res=StrictMath.asin(x);break;case "acos":res=StrictMath.acos(x);break;
    case "log":res=StrictMath.log(x);break;case "logBase2":res=StrictMath.log(x)/StrictMath.log(2.0);break;default:res=StrictMath.log10(x);}
    o.printf("%016x%n",Double.doubleToRawLongBits(res)); } o.flush(); } }
