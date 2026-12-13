// Overview map: study boxes and sites from sites.geojson (written by build.py).
(function () {
  var COLORS = { port: "#1f77b4", naval: "#d62728", military: "#9467bd", reservoir: "#17becf", energy: "#e6852e", damworks: "#2ca02c" };
  var LINKS = { port: "port.html", naval: "naval.html", military: "military.html", reservoir: "reservoirs.html", energy: "thar.html", damworks: "dams.html" };

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function init() {
    var el = document.getElementById("map");
    if (!el || typeof L === "undefined") return;
    var map = L.map(el, { scrollWheelZoom: false }).setView([29.5, 68.0], 5);

    var osm = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18, attribution: "&copy; OpenStreetMap contributors"
    });
    var sat = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
        maxZoom: 18, attribution: "Imagery &copy; Esri, Maxar, Earthstar Geographics"
      });
    sat.addTo(map);
    L.control.layers({ "Satellite (Esri)": sat, "Map (OpenStreetMap)": osm }).addTo(map);

    fetch("sites.geojson").then(function (r) { return r.json(); }).then(function (gj) {
      var layer = L.geoJSON(gj, {
        // style applies to boxes only; points get their look in pointToLayer
        // (Leaflet would otherwise apply this style to the dots too).
        style: function (f) {
          if (f.properties.kind === "line") return { color: COLORS[f.properties.study], weight: 3, opacity: 0.9 };
          if (f.properties.kind !== "box") return {};
          return { color: COLORS[f.properties.study], weight: 2, fillOpacity: 0.05, dashArray: "6 4" };
        },
        pointToLayer: function (f, latlng) {
          return L.circleMarker(latlng, {
            radius: 6, color: "#fff", weight: 1.5,
            fillColor: COLORS[f.properties.study], fillOpacity: 0.95
          });
        },
        onEachFeature: function (f, l) {
          var p = f.properties;
          var html = "<b>" + esc(p.name) + "</b>";
          if (p.note) html += "<br>" + esc(p.note);
          html += '<br><a href="' + LINKS[p.study] + '">Open the report</a>';
          l.bindPopup(html);
        }
      }).addTo(map);
      map.invalidateSize();
      map.fitBounds(layer.getBounds(), { padding: [20, 20], maxZoom: 12 });
    }).catch(function () {
      el.insertAdjacentHTML("beforeend", '<p class="muted" style="padding:12px">Map data could not be loaded.</p>');
    });

    var legend = L.control({ position: "bottomleft" });
    legend.onAdd = function () {
      var d = L.DomUtil.create("div");
      d.style.cssText = "background:rgba(255,255,255,.9);color:#222;padding:6px 8px;border-radius:6px;font:12px system-ui";
      d.innerHTML = Object.keys(COLORS).map(function (k) {
        return '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:' +
          COLORS[k] + ';margin-right:4px"></span>' + { port: "Port", naval: "Naval", military: "Military", reservoir: "Reservoir", energy: "Coal and rail", damworks: "Dam works" }[k];
      }).join("&nbsp;&nbsp;");
      return d;
    };
    legend.addTo(map);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
