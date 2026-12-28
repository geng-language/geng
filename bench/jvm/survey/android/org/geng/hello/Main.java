package org.geng.hello;
import android.app.Activity; import android.os.Bundle; import android.widget.*;
public final class Main extends Activity {
  sealed interface Msg permits Inc, Dec {} record Inc() implements Msg {} record Dec() implements Msg {}
  private int model = 0; private TextView text;
  static int update(Msg m, int n) { return switch (m) { case Inc i -> n + 1; case Dec d -> n - 1; }; }
  private void send(Msg m) { model = update(m, model); text.setText(Integer.toString(model)); }
  private Button button(String s, Msg m) { Button b = new Button(this); b.setText(s); b.setOnClickListener(v -> send(m)); return b; }
  @Override protected void onCreate(Bundle b) { super.onCreate(b); LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); text = new TextView(this); text.setText("0");
    l.addView(button("+", new Inc())); l.addView(text); l.addView(button("-", new Dec())); setContentView(l); }
}
