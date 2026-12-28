import com.android.apksig.*; import java.io.*; import java.security.*; import java.security.cert.*; import java.util.*;
public class Sign { public static void main(String[] a) throws Exception { KeyStore k = KeyStore.getInstance("PKCS12"); char[] p = "geng-debug".toCharArray(); k.load(new FileInputStream(a[0]), p);
  var c = new ApkSigner.SignerConfig.Builder("geng", (PrivateKey) k.getKey("geng", p), List.of((X509Certificate) k.getCertificate("geng"))).build();
  new ApkSigner.Builder(List.of(c)).setInputApk(new File(a[1])).setOutputApk(new File(a[2])).setMinSdkVersion(26).build().sign();
  var r = new ApkVerifier.Builder(new File(a[2])).setMinCheckedPlatformVersion(26).build().verify(); System.out.println("verified " + r.isVerified() + " v2 " + r.isVerifiedUsingV2Scheme() + " v3 " + r.isVerifiedUsingV3Scheme() + " errors " + r.getErrors()); } }
