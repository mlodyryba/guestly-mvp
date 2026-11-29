export const DEFAULT_TENANT_ID = "11111111-1111-1111-1111-111111111111";

export interface RoomDTO {
  id_pokoju: number;
  id_obiektu: number;
  id_typu: number;
  numer: string;
  pietro: number;
  stan: string;
  czysty: boolean;
}

export interface ReservationRoomDTO {
  id_pokoju: number;
  cena_za_noc: string;
}

export interface ReservationDTO {
  id_rezerwacji: number;
  tenant_id: string;
  id_obiektu: number;
  id_goscia: number;
  data_utworzenia: string;
  data_od: string;
  data_do: string;
  liczba_osob: number;
  status: string;
  zrodlo: string;
  pokoje_rezerwacji: ReservationRoomDTO[];
}

export interface StockStatusDTO {
  id_stanu: number;
  id_obiektu: number;
  nazwa_artykulu: string;
  jednostka: string;
  ilosc_dostepna: string;
  prog_minimalny: string;
  alert_zaopatrzeniowy: boolean;
  ostatnia_aktualizacja: string;
}

export interface DailyForecastDTO {
  data_prognozy: string;
  prognozowani_goscie: number;
  prognozowane_roboczogodziny: string;
  rekomendowany_personel_zmian: number;
}

export interface ForecastSummaryDTO {
  tenant_id: string;
  property_id: number;
  horizon_days: number;
  total_predicted_guests: number;
  total_housekeeping_hours: string;
  daily_forecasts: DailyForecastDTO[];
}

async function handleJson<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
        ? data.detail.map((d: { msg?: string }) => d.msg).join("; ")
        : `Błąd HTTP ${res.status}`;
    throw new Error(detail);
  }
  return data as T;
}

export const api = {
  async seedAll() {
    const [b, r] = await Promise.all([
      fetch("/api/bookings/seed", { method: "POST" }).then(handleJson),
      fetch("/api/resources/seed", { method: "POST" }).then(handleJson),
    ]);
    return { bookings: b, resources: r };
  },

  async getAvailableRooms(propertyId: number, dateFrom: string, dateTo: string) {
    const q = new URLSearchParams({
      tenant_id: DEFAULT_TENANT_ID,
      property_id: String(propertyId),
      date_from: dateFrom,
      date_to: dateTo,
    });
    return fetch(`/api/bookings/rooms/available?${q}`).then(handleJson<RoomDTO[]>);
  },

  async listReservations(propertyId: number) {
    const q = new URLSearchParams({
      tenant_id: DEFAULT_TENANT_ID,
      property_id: String(propertyId),
    });
    return fetch(`/api/bookings/reservations?${q}`).then(handleJson<ReservationDTO[]>);
  },

  async createReservation(payload: {
    property_id: number;
    guest_id: number;
    room_ids: number[];
    date_from: string;
    date_to: string;
    guests_count: number;
    source: string;
  }) {
    return fetch("/api/bookings/reservations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        tenant_id: DEFAULT_TENANT_ID,
        ...payload,
      }),
    }).then(handleJson<ReservationDTO>);
  },

  async cancelReservation(reservationId: number) {
    const q = new URLSearchParams({ tenant_id: DEFAULT_TENANT_ID });
    return fetch(`/api/bookings/reservations/${reservationId}/cancel?${q}`, {
      method: "PATCH",
    }).then(handleJson<{ id_rezerwacji: number; status: string; message: string }>);
  },

  async getStock(propertyId: number) {
    const q = new URLSearchParams({
      tenant_id: DEFAULT_TENANT_ID,
      property_id: String(propertyId),
    });
    return fetch(`/api/resources/stock?${q}`).then(handleJson<StockStatusDTO[]>);
  },

  async generateForecast(propertyId: number, horizonDays: number) {
    return fetch("/api/forecasts/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        tenant_id: DEFAULT_TENANT_ID,
        property_id: propertyId,
        horizon_days: horizonDays,
      }),
    }).then(handleJson<ForecastSummaryDTO>);
  },
};
