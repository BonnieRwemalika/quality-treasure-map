"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { StateAdapter } from "@/lib/types";

interface Props {
  selected: string;
  onChange: (code: string) => void;
}

const FALLBACK: StateAdapter[] = [
  {
    state_code: "MA",
    state_name: "Massachusetts",
    adapter_status: "active",
    sources_available: [],
    facility_count: 10,
    provider_count: 0,
    last_run_at: null,
  },
];

export default function StateSelector({ selected, onChange }: Props) {
  const [states, setStates] = useState<StateAdapter[]>(FALLBACK);

  useEffect(() => {
    async function load() {
      try {
        const { data, error } = await supabase
          .from("state_adapters")
          .select("*")
          .in("adapter_status", ["active", "national_only"])
          .order("state_name");
        if (!error && data && data.length > 0) {
          setStates(data as StateAdapter[]);
        }
      } catch {
        // silently fall back to MA
      }
    }
    load();
  }, []);

  return (
    <select
      className="filter-select"
      value={selected}
      onChange={(e) => onChange(e.target.value)}
      style={{ fontSize: "0.78rem", padding: "0.3rem 0.65rem" }}
    >
      {states.map((s) => (
        <option key={s.state_code} value={s.state_code}>
          {s.state_name}
          {s.adapter_status === "national_only" ? " (baseline)" : ""}
        </option>
      ))}
    </select>
  );
}
