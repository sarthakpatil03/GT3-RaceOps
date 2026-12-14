import React from "react";
import { CarFront, Shield } from "lucide-react";

export default function TeamCarPanel({ team, car }) {
  return (
    <section className="panel-surface rounded-xl p-5 border border-slate-800/80">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div>
          <div className="flex items-center gap-2 mb-3">
            <Shield className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
              Team Profile
            </h2>
          </div>
          {!team ? (
            <p className="text-xs text-slate-400">Team metadata unavailable.</p>
          ) : (
            <dl className="grid grid-cols-2 gap-3 rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5 text-xs">
              <div>
                <dt className="text-slate-400">Team</dt>
                <dd className="font-semibold text-white mt-0.5">{team.name}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Category</dt>
                <dd className="font-medium text-cyan-300 mt-0.5">{team.category}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Headquarters</dt>
                <dd className="text-slate-200 mt-0.5">{team.headquarters}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Series</dt>
                <dd className="text-slate-200 mt-0.5">{team.series}</dd>
              </div>
            </dl>
          )}
        </div>

        <div>
          <div className="flex items-center gap-2 mb-3">
            <CarFront className="h-4 w-4 text-blue-400" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
              Vehicle Specifications ({car?.car_id || "APEX-01"})
            </h2>
          </div>
          {!car ? (
            <p className="text-xs text-slate-400">Vehicle specifications unavailable.</p>
          ) : (
            <dl className="grid grid-cols-2 sm:grid-cols-3 gap-3 rounded-lg bg-obsidian-950/80 border border-slate-800 p-3.5 text-xs">
              <div>
                <dt className="text-slate-400">Powertrain</dt>
                <dd className="font-medium text-white mt-0.5">{car.engine}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Gearbox</dt>
                <dd className="text-slate-200 mt-0.5">{car.gearbox}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Class / Weight</dt>
                <dd className="font-mono text-slate-200 mt-0.5">
                  {car.class} • {car.dry_weight_kg} kg
                </dd>
              </div>
              <div>
                <dt className="text-slate-400">Max RPM</dt>
                <dd className="font-mono text-cyan-300 mt-0.5">{car.max_rpm}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Fuel Capacity</dt>
                <dd className="font-mono text-emerald-300 mt-0.5">
                  {car.fuel_capacity_litres} L
                </dd>
              </div>
              <div>
                <dt className="text-slate-400">Tyre Window</dt>
                <dd className="font-mono text-slate-200 mt-0.5">
                  {car.optimal_tyre_temp_c?.min}–{car.optimal_tyre_temp_c?.max} °C
                </dd>
              </div>
            </dl>
          )}
        </div>
      </div>
    </section>
  );
}
