import React, { useEffect, useState } from "react";
import {
  api,
  DEFAULT_TENANT_ID,
  ForecastSummaryDTO,
  ReservationDTO,
  RoomDTO,
  StockStatusDTO,
} from "./api";

type Tab = "bookings" | "resources" | "forecast";

const PROPERTIES = [
  { id: 1, name: "Guestly Grand Kraków", city: "Kraków" },
  { id: 2, name: "Guestly Seaside Gdańsk", city: "Gdańsk" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>("bookings");
  const [propertyId, setPropertyId] = useState<number>(1);
  const [toast, setToast] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [loading, setLoading] = useState(false);

  // Bookings state
  const [dateFrom, setDateFrom] = useState("2026-12-10");
  const [dateTo, setDateTo] = useState("2026-12-13");
  const [availableRooms, setAvailableRooms] = useState<RoomDTO[]>([]);
  const [reservations, setReservations] = useState<ReservationDTO[]>([]);
  const [selectedRoomId, setSelectedRoomId] = useState<number>(1);
  const [guestsCount, setGuestsCount] = useState<number>(2);
  const [source, setSource] = useState<string>("strona_www");

  // Resources state
  const [stock, setStock] = useState<StockStatusDTO[]>([]);

  // Forecast state
  const [horizonDays, setHorizonDays] = useState<number>(14);
  const [forecast, setForecast] = useState<ForecastSummaryDTO | null>(null);

  const showToast = (type: "success" | "error", text: string) => {
    setToast({ type, text });
    setTimeout(() => setToast(null), 5000);
  };

  const refreshData = async (propId = propertyId) => {
    try {
      const [resList, stockList, roomsList] = await Promise.all([
        api.listReservations(propId),
        api.getStock(propId),
        api.getAvailableRooms(propId, dateFrom, dateTo).catch(() => []),
      ]);
      setReservations(resList);
      setStock(stockList);
      setAvailableRooms(roomsList);
      if (roomsList.length > 0 && !roomsList.some((r) => r.id_pokoju === selectedRoomId)) {
        setSelectedRoomId(roomsList[0].id_pokoju);
      }
    } catch {
      // Initial empty state before seed
    }
  };

  useEffect(() => {
    refreshData(propertyId);
  }, [propertyId]);

  const handleSeed = async () => {
    setLoading(true);
    try {
      await api.seedAll();
      await refreshData(propertyId);
      showToast("success", "Zainicjalizowano dane testowe sieci obiektów oraz magazynu.");
    } catch (e: unknown) {
      showToast("error", (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleSearchRooms = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const rooms = await api.getAvailableRooms(propertyId, dateFrom, dateTo);
      setAvailableRooms(rooms);
      if (rooms.length > 0) setSelectedRoomId(rooms[0].id_pokoju);
      showToast("success", `Znaleziono wolnych pokoi: ${rooms.length}`);
    } catch (e: unknown) {
      showToast("error", (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateReservation = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const created = await api.createReservation({
        property_id: propertyId,
        guest_id: 1,
        room_ids: [selectedRoomId],
        date_from: dateFrom,
        date_to: dateTo,
        guests_count: guestsCount,
        source,
      });
      showToast(
        "success",
        `Utworzono rezerwację #${created.id_rezerwacji}. Zdarzenie wysłane do RabbitMQ.`
      );
      setTimeout(() => refreshData(propertyId), 400);
    } catch (e: unknown) {
      showToast("error", (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleCancelReservation = async (id: number) => {
    setLoading(true);
    try {
      const res = await api.cancelReservation(id);
      showToast("success", res.message);
      setTimeout(() => refreshData(propertyId), 400);
    } catch (e: unknown) {
      showToast("error", (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateForecast = async () => {
    setLoading(true);
    try {
      const data = await api.generateForecast(propertyId, horizonDays);
      setForecast(data);
      showToast("success", `Wygenerowano prognozę ML na ${horizonDays} dni.`);
    } catch (e: unknown) {
      showToast("error", (e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const activeReservationsCount = reservations.filter((r) => r.status !== "anulowana").length;
  const alertsCount = stock.filter((s) => s.alert_zaopatrzeniowy).length;

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">G</div>
          <div>
            <div className="brand-name">Guestly</div>
            <div className="brand-sub">PMS / ERP Cloud SaaS</div>
          </div>
        </div>

        <div className="sidebar-section">
          <label className="sidebar-label">Aktywny obiekt sieci</label>
          <select
            className="select-input"
            value={propertyId}
            onChange={(e) => setPropertyId(Number(e.target.value))}
          >
            {PROPERTIES.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>

        <nav className="nav">
          <button
            className={`nav-btn ${activeTab === "bookings" ? "active" : ""}`}
            onClick={() => setActiveTab("bookings")}
          >
            <span>Rezerwacje i Pokoje</span>
            <span className="pill">{activeReservationsCount}</span>
          </button>
          <button
            className={`nav-btn ${activeTab === "resources" ? "active" : ""}`}
            onClick={() => {
              setActiveTab("resources");
              refreshData(propertyId);
            }}
          >
            <span>Zasoby i Magazyn</span>
            {alertsCount > 0 && <span className="pill danger">{alertsCount}</span>}
          </button>
          <button
            className={`nav-btn ${activeTab === "forecast" ? "active" : ""}`}
            onClick={() => setActiveTab("forecast")}
          >
            <span>Predykcja AI / ML</span>
            <span className="pill accent">ML</span>
          </button>
        </nav>

        <div className="sidebar-footer">
          <div className="tenant-box">
            <div className="tenant-title">Multi-tenant ID</div>
            <code className="tenant-id">{DEFAULT_TENANT_ID.slice(0, 18)}...</code>
          </div>
          <button className="btn-secondary full" onClick={handleSeed} disabled={loading}>
            Inicjalizuj dane (Seed)
          </button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h1>
              {activeTab === "bookings" && "Zarządzanie Rezerwacjami (Front-Office)"}
              {activeTab === "resources" && "Zasoby Sanitarno-Higieniczne (EDA)"}
              {activeTab === "forecast" && "Predykcja Obłożenia i Personelu (AI/ML)"}
            </h1>
            <p className="subtitle">
              Obiekt: <strong>{PROPERTIES.find((p) => p.id === propertyId)?.name}</strong> ·
              Komunikacja: REST API + RabbitMQ Event Bus
            </p>
          </div>
          <button className="btn-outline" onClick={() => refreshData(propertyId)}>
            Odśwież dane
          </button>
        </header>

        {toast && (
          <div className={`toast ${toast.type}`}>
            <strong>{toast.type === "success" ? "Sukces:" : "Błąd:"}</strong> {toast.text}
          </div>
        )}

        <section className="kpi-grid">
          <div className="kpi-card">
            <span className="kpi-label">Aktywne rezerwacje</span>
            <span className="kpi-value">{activeReservationsCount}</span>
            <span className="kpi-meta">z {reservations.length} łącznie w obiekcie</span>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Wolne pokoje (wybrany termin)</span>
            <span className="kpi-value">{availableRooms.length}</span>
            <span className="kpi-meta">
              {dateFrom} → {dateTo}
            </span>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Alerty magazynowe</span>
            <span className={`kpi-value ${alertsCount > 0 ? "text-danger" : "text-ok"}`}>
              {alertsCount}
            </span>
            <span className="kpi-meta">artykuły poniżej progu minimalnego</span>
          </div>
          <div className="kpi-card">
            <span className="kpi-label">Prognoza obłożenia</span>
            <span className="kpi-value">
              {forecast ? `${forecast.total_predicted_guests} os.` : "—"}
            </span>
            <span className="kpi-meta">
              {forecast ? `horyzont ${forecast.horizon_days} dni` : "uruchom model ML"}
            </span>
          </div>
        </section>

        {activeTab === "bookings" && (
          <div className="content-grid">
            <div className="card">
              <h2>Nowa rezerwacja</h2>
              <form onSubmit={handleCreateReservation} className="form">
                <div className="form-row">
                  <div className="field">
                    <label>Data zameldowania</label>
                    <input
                      type="date"
                      value={dateFrom}
                      onChange={(e) => setDateFrom(e.target.value)}
                      required
                    />
                  </div>
                  <div className="field">
                    <label>Data wymeldowania</label>
                    <input
                      type="date"
                      value={dateTo}
                      onChange={(e) => setDateTo(e.target.value)}
                      required
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="field">
                    <label>Pokój (ID pokoju)</label>
                    <select
                      value={selectedRoomId}
                      onChange={(e) => setSelectedRoomId(Number(e.target.value))}
                    >
                      {availableRooms.length > 0 ? (
                        availableRooms.map((r) => (
                          <option key={r.id_pokoju} value={r.id_pokoju}>
                            Pokój {r.numer} (piętro {r.pietro}, ID: {r.id_pokoju})
                          </option>
                        ))
                      ) : (
                        <option value={1}>Pokój 101 (ID: 1)</option>
                      )}
                    </select>
                  </div>
                  <div className="field">
                    <label>Liczba gości</label>
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={guestsCount}
                      onChange={(e) => setGuestsCount(Number(e.target.value))}
                      required
                    />
                  </div>
                </div>

                <div className="field">
                  <label>Kanał sprzedaży (źródło)</label>
                  <select value={source} onChange={(e) => setSource(e.target.value)}>
                    <option value="strona_www">Strona WWW (bezpośrednia)</option>
                    <option value="telefon">Telefon / Recepcja</option>
                    <option value="email">E-mail</option>
                    <option value="osobiscie">Osobiście</option>
                  </select>
                </div>

                <div className="form-actions">
                  <button
                    type="button"
                    className="btn-outline"
                    onClick={handleSearchRooms}
                    disabled={loading}
                  >
                    Sprawdź dostępność
                  </button>
                  <button type="submit" className="btn-primary" disabled={loading}>
                    Utwórz rezerwację
                  </button>
                </div>
              </form>
            </div>

            <div className="card">
              <h2>Lista rezerwacji w obiekcie</h2>
              {reservations.length === 0 ? (
                <p className="empty">
                  Brak rezerwacji. Kliknij „Inicjalizuj dane (Seed)” w lewym dolnym rogu, a
                  następnie utwórz pierwszą rezerwację.
                </p>
              ) : (
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Termin</th>
                        <th>Goście</th>
                        <th>Źródło</th>
                        <th>Status</th>
                        <th>Akcja</th>
                      </tr>
                    </thead>
                    <tbody>
                      {reservations.map((r) => (
                        <tr key={r.id_rezerwacji}>
                          <td>#{r.id_rezerwacji}</td>
                          <td>
                            {r.data_od} → {r.data_do}
                          </td>
                          <td>{r.liczba_osob} os.</td>
                          <td>{r.zrodlo}</td>
                          <td>
                            <span
                              className={`badge ${
                                r.status === "anulowana" ? "badge-muted" : "badge-ok"
                              }`}
                            >
                              {r.status}
                            </span>
                          </td>
                          <td>
                            {r.status !== "anulowana" && (
                              <button
                                className="btn-danger-sm"
                                onClick={() => handleCancelReservation(r.id_rezerwacji)}
                              >
                                Anuluj
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {activeTab === "resources" && (
          <div className="card">
            <div className="card-header">
              <div>
                <h2>Stany magazynowe artykułów sanitarno-higienicznych</h2>
                <p className="subtitle">
                  Aktualizowane automatycznie po zdarzeniach <code>reservation.created</code> i{" "}
                  <code>reservation.cancelled</code> z brokera RabbitMQ.
                </p>
              </div>
            </div>
            {stock.length === 0 ? (
              <p className="empty">
                Brak danych magazynowych dla tego obiektu (dane testowe seed tworzone są dla
                obiektu #1 — Guestly Grand Kraków).
              </p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Artykuł</th>
                      <th>Dostępna ilość</th>
                      <th>Próg minimalny</th>
                      <th>Poziom zapasu</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stock.map((s) => {
                      const avail = Number(s.ilosc_dostepna);
                      const min = Number(s.prog_minimalny);
                      const pct = Math.min(100, Math.round((avail / (min * 2)) * 100));
                      return (
                        <tr key={s.id_stanu}>
                          <td>
                            <strong>{s.nazwa_artykulu}</strong>
                          </td>
                          <td>
                            {avail.toFixed(2)} {s.jednostka}
                          </td>
                          <td>
                            {min.toFixed(2)} {s.jednostka}
                          </td>
                          <td style={{ width: 180 }}>
                            <div className="progress-bg">
                              <div
                                className={`progress-fill ${
                                  s.alert_zaopatrzeniowy ? "danger" : "ok"
                                }`}
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </td>
                          <td>
                            {s.alert_zaopatrzeniowy ? (
                              <span className="badge badge-danger">ALERT ZAOPATRZENIOWY</span>
                            ) : (
                              <span className="badge badge-ok">OK</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {activeTab === "forecast" && (
          <div className="card">
            <div className="card-header">
              <div>
                <h2>Prognozowanie napływu gości i zmian personelu (Pandas + Scikit-learn)</h2>
                <p className="subtitle">
                  Model regresji liniowej z cechą sezonowości weekendowej wyliczający obłożenie i
                  wymagane roboczogodziny Housekeeping.
                </p>
              </div>
              <div className="forecast-controls">
                <select
                  className="select-input"
                  value={horizonDays}
                  onChange={(e) => setHorizonDays(Number(e.target.value))}
                >
                  <option value={7}>Horyzont: 7 dni</option>
                  <option value={14}>Horyzont: 14 dni</option>
                  <option value={21}>Horyzont: 21 dni</option>
                  <option value={30}>Horyzont: 30 dni</option>
                </select>
                <button
                  className="btn-primary"
                  onClick={handleGenerateForecast}
                  disabled={loading}
                >
                  Generuj prognozę ML
                </button>
              </div>
            </div>

            {!forecast ? (
              <p className="empty">
                Kliknij „Generuj prognozę ML”, aby uruchomić model predykcyjny dla wybranego
                obiektu.
              </p>
            ) : (
              <>
                <div className="chart-box">
                  <div className="chart-title">
                    Prognozowana liczba gości dziennie (ciemniejszy kolor = pik weekendowy)
                  </div>
                  <div className="bar-chart">
                    {forecast.daily_forecasts.map((d) => {
                      const maxG = Math.max(
                        ...forecast.daily_forecasts.map((x) => x.prognozowani_goscie),
                        1
                      );
                      const heightPct = Math.round((d.prognozowani_goscie / maxG) * 100);
                      const dayOfWeek = new Date(d.data_prognozy).getDay();
                      const isWeekend = dayOfWeek === 5 || dayOfWeek === 6 || dayOfWeek === 0;
                      return (
                        <div className="bar-col" key={d.data_prognozy}>
                          <span className="bar-val">{d.prognozowani_goscie}</span>
                          <div
                            className={`bar ${isWeekend ? "weekend" : ""}`}
                            style={{ height: `${heightPct}%` }}
                            title={`${d.data_prognozy}: ${d.prognozowani_goscie} gości, ${d.prognozowane_roboczogodziny} h`}
                          />
                          <span className="bar-label">{d.data_prognozy.slice(5)}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div className="table-wrap" style={{ marginTop: 20 }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Data prognozy</th>
                        <th>Prognozowani goście</th>
                        <th>Roboczogodziny Housekeeping</th>
                        <th>Rekomendowana liczba zmian (8h)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {forecast.daily_forecasts.map((d) => (
                        <tr key={d.data_prognozy}>
                          <td>{d.data_prognozy}</td>
                          <td>
                            <strong>{d.prognozowani_goscie} os.</strong>
                          </td>
                          <td>{d.prognozowane_roboczogodziny} h</td>
                          <td>
                            <span className="badge badge-info">
                              {d.rekomendowany_personel_zmian} zmiany
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
