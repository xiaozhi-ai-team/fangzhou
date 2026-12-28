package com.peter.hello;

import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;

public class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        TextView tv = new TextView(this);
        tv.setText("Peter VM OK");
        tv.setTextSize(32);
        setContentView(tv);
        Log.i("PeterHello", "onCreate done, VM smoke OK");
    }
}
