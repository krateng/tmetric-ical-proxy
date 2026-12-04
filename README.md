Run the server with env variables:
* `TMETRIC_TOKEN` - your TMetric API token  
* `OWN_TOKEN` - an arbitrary string you use for authentication to the proxy

Expose port 4242 (or map it)

Then subscribe from your calendar application to `http://yourserver.tld:4242/timeoff.ics?token=OWNTOKENYOUJUSTSET` or of course your respective HTTPS proxy address.
