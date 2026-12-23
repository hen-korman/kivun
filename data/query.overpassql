[out:json][timeout:120];
area["boundary"="administrative"]["name"="גבעתיים"]->.g;
(
  way(area.g)["highway"~"^(primary|secondary|tertiary|unclassified|residential|living_street|service|primary_link|secondary_link|tertiary_link|pedestrian)$"]["name"];
)->.roads;
.roads out geom tags;
(
  node(area.g)["addr:housenumber"]["addr:street"];
  way(area.g)["addr:housenumber"]["addr:street"];
);
out center tags;
rel["boundary"="administrative"]["name"="גבעתיים"];
out geom;
