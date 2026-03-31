import { useEffect, useRef, useState } from "react";

import { ApiError, fetchOverview, getDashboardWsUrl } from "../api/client";
import type { DashboardSnapshot } from "../types/dashboard";

export function useDashboardStream(token: string | null, onUnauthorized: () => void) {
  const [data, setData] = useState<DashboardSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [streamStatus, setStreamStatus] = useState("connecting");
  const pollRef = useRef<number | null>(null);

  useEffect(() => {
    if (!token) {
      setData(null);
      setLoading(false);
      setStreamStatus("locked");
      return;
    }

    let closed = false;

    const hydrate = async () => {
      try {
        const snapshot = await fetchOverview(token);
        if (!closed) {
          setData(snapshot);
          setLoading(false);
        }
      } catch (error) {
        if (!closed) {
          if (error instanceof ApiError && error.status === 401) {
            onUnauthorized();
            return;
          }
          setLoading(false);
          setStreamStatus("degraded");
        }
      }
    };

    void hydrate();

    const websocket = new WebSocket(getDashboardWsUrl(token));
    websocket.onopen = () => setStreamStatus("live");
    websocket.onmessage = (event) => {
      setData(JSON.parse(event.data) as DashboardSnapshot);
      setLoading(false);
    };
    websocket.onerror = () => setStreamStatus("degraded");
    websocket.onclose = () => {
      setStreamStatus("polling");
      if (pollRef.current === null) {
        pollRef.current = window.setInterval(() => {
          void fetchOverview(token)
            .then(setData)
            .catch((error: unknown) => {
              if (error instanceof ApiError && error.status === 401) {
                onUnauthorized();
              }
            });
        }, 3000);
      }
    };

    return () => {
      closed = true;
      websocket.close();
      if (pollRef.current !== null) {
        window.clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [token, onUnauthorized]);

  return { data, loading, streamStatus, setData };
}
