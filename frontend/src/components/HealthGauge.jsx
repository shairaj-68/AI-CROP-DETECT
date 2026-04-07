import PropTypes from "prop-types";

export default function HealthGauge({ score = 0, label = "Unknown" }) {
  const normalized = Math.max(0, Math.min(100, score));
  let color = "bg-rose-500";
  if (normalized >= 90) {
    color = "bg-emerald-500";
  } else if (normalized >= 60) {
    color = "bg-lime-500";
  } else if (normalized >= 30) {
    color = "bg-amber-500";
  }

  return (
    <div className="card animate-rise">
      <h3 className="text-lg font-bold text-main">Crop Health Score</h3>
      <div className="mt-3 h-4 w-full rounded-full bg-slate-200/70 dark:bg-black/40 overflow-hidden">
        <div className={`${color} h-full transition-all duration-700`} style={{ width: `${normalized}%` }} />
      </div>
      <div className="mt-2 flex justify-between text-sm font-semibold text-main">
        <span>{normalized}/100</span>
        <span>{label}</span>
      </div>
      <p className="text-xs mt-2 text-muted">90-100 Healthy, 60-89 Mild infection, 30-59 Moderate risk, below 30 Severe damage.</p>
    </div>
  );
}

HealthGauge.propTypes = {
  score: PropTypes.number,
  label: PropTypes.string,
};
