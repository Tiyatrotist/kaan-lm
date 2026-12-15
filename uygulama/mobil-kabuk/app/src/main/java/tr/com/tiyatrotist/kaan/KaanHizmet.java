package tr.com.tiyatrotist.kaan;

import com.google.androidbrowserhelper.playbilling.digitalgoods.DigitalGoodsRequestHandler;
import com.google.androidbrowserhelper.trusted.DelegationService;

/** Chrome'un bağlandığı TWA hizmeti + Play Billing (Digital Goods API) köprüsü. Siteden çağrılmadıkça hiçbir şey yapmaz. */
public class KaanHizmet extends DelegationService {
    @Override
    public void onCreate() {
        super.onCreate();
        registerExtraCommandHandler(new DigitalGoodsRequestHandler(getApplicationContext()));
    }
}
