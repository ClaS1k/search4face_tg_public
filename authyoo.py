from yoomoney import Authorize

# "6E9A194EC71DE46DAB2808B98CD1557C333DD49EF7C928E913AF63ADB1DA6834"
# YOOMONEY Danjo


Authorize(
      client_id="",
      redirect_uri="https://t.me",
      scope=["account-info",
             "operation-history",
             "operation-details",
             "incoming-transfers",
             "payment-p2p",
             "payment-shop",
             ],
         client_secret = ""
      )
     