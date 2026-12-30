/*
  STORE LINK: the only thing to change when the store is ready.

  Paste the Payhip direct checkout link between the quotes, e.g.
    BUY_URL: "https://payhip.com/buy?link=XXXX"
  (XXXX is the product code from its page link https://payhip.com/b/XXXX. This link opens the
  checkout straight away, skipping the Payhip product page.)
  While it's empty, every Buy button on the page says "Coming soon" and does nothing.
*/
window.UPRIGHT_CONFIG = {
  BUY_URL: "https://payhip.com/buy?link=g3WJt",
  // THE PRICE: the only place it appears on the site (the buy buttons read "Buy for " + PRICE).
  // When you change the price on Payhip, change it here too. Nothing else needs updating.
  PRICE: "$12",
  // Audio demos (walking line, mic comparison, the Example MIDI play buttons). false hides every
  // player until the re-recording; the MP3s stay in assets/audio/. See README before turning on.
  SHOW_AUDIO: true
};
