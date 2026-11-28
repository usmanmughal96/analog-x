(function () {
  "use strict";
  if (window.__ANALOGX_ANALYTICS_LOADED__) return;
  window.__ANALOGX_ANALYTICS_LOADED__ = true;

  !function (t, e) {
    var o, n, p, r;
    e.__SV || (window.posthog = e, e._i = [], e.init = function (i, s, a) {
      function g(t, e) {
        var o = e.split(".");
        2 == o.length && (t = t[o[0]], e = o[1]);
        t[e] = function () { t.push([e].concat(Array.prototype.slice.call(arguments, 0))); };
      }
      (p = t.createElement("script")).type = "text/javascript";
      p.crossOrigin = "anonymous";
      p.async = !0;
      p.src = s.api_host.replace(".i.posthog.com", "-assets.i.posthog.com") + "/static/array.js";
      (r = t.getElementsByTagName("script")[0]).parentNode.insertBefore(p, r);
      var u = e;
      void 0 !== a ? u = e[a] = [] : a = "posthog";
      u.people = u.people || [];
      u.toString = function (t) { var e = "posthog"; return "posthog" !== a && (e += "." + a), t || (e += " (stub)"), e; };
      u.people.toString = function () { return u.toString(1) + ".people (stub)"; };
      o = "init capture identify alias people.set people.set_once people.unset people.increment people.append people.remove people.group reset group setPersonProperties setPersonPropertiesForFlags unsetPersonPropertiesForFlags resetGroups setGroupPropertiesForFlags removeGroupPropertiesForFlags on onFeatureFlags getFeatureFlag getFeatureFlagPayload isFeatureEnabled reloadFeatureFlags updateEarlyAccessFeatureEnrollment getActiveMatchingSurveys getSurveys getSurvey onSessionId getSessionId get_distinct_id getGroups get_session_id startSessionRecording stopSessionRecording sessionRecordingStarted captureException".split(" ");
      for (n = 0; n < o.length; n++) g(u, o[n]);
      e._i.push([i, s, a]);
    }, e.__SV = 1);
  }(document, window.posthog || []);

  window.posthog.init("phc_A2Zja8JftKTN6CSSubQGZYaLCDRMCr6MNSAHgvJTf7gN", {
    api_host: "https://us.i.posthog.com",
    person_profiles: "identified_only",
    autocapture: false,
    capture_pageview: true,
    capture_pageleave: true,
    disable_session_recording: true
  });

  window.analogxTrackDemoSlide = function (slideNumber, slideCount, slideTitle) {
    if (!window.posthog || typeof window.posthog.capture !== "function") return;
    window.posthog.capture("analogx_demo_slide_view", {
      slide_number: slideNumber,
      slide_count: slideCount,
      slide_title: String(slideTitle || "").slice(0, 120)
    });
  };

  function trackInitialSlide() {
    if (!/\/demo\.html$/i.test(location.pathname)) return;
    var slides = document.querySelectorAll(".slide");
    if (!slides.length) return;
    var active = document.querySelector(".slide.active") || slides[0];
    var index = Array.prototype.indexOf.call(slides, active);
    var heading = active.querySelector("h1,h2");
    window.analogxTrackDemoSlide(index + 1, slides.length, heading ? heading.textContent.trim() : "");
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", trackInitialSlide, { once: true });
  } else {
    trackInitialSlide();
  }
})();