import { MapContainer, TileLayer, useMapEvents } from "react-leaflet";

export const CATEGORIES = ["Wildfires", "Severe Storms", "Volcanoes", "Floods", "Sea and Lake Ice", "Earthquakes"];

export const COLORS = {
  Wildfires: "#e8590c",
  "Severe Storms": "#7048e8",
  Volcanoes: "#c92a2a",
  Floods: "#1971c2",
  "Sea and Lake Ice": "#0c8599",
  Earthquakes: "#5c940d",
};

export function WorldMap({ children }) {
  return (
    <MapContainer center={[20, 0]} zoom={2} minZoom={2} className="map" worldCopyJump>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {children}
    </MapContainer>
  );
}

/** Calls onPick({latitude, longitude}) when the map is clicked. */
export function ClickToPick({ onPick }) {
  useMapEvents({
    click: (e) => {
      const lng = ((((e.latlng.lng + 180) % 360) + 360) % 360) - 180; // map can scroll past ±180
      onPick({ latitude: +e.latlng.lat.toFixed(3), longitude: +lng.toFixed(3) });
    },
  });
  return null;
}

export function Legend() {
  return (
    <div className="legend">
      {CATEGORIES.map((c) => (
        <span key={c}>
          <i className="dot" style={{ background: COLORS[c] }} /> {c}
        </span>
      ))}
    </div>
  );
}
