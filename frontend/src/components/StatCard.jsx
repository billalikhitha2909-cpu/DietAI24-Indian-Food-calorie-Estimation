function StatCard({ title, value, unit, icon, color, subtitle }) {
  return (
    <div className="stat-card">
      <div
        className="stat-icon"
        style={{ backgroundColor: color }}
      >
        {icon}
      </div>

      <div className="stat-info">
        <p className="stat-title">{title}</p>

        <h2 className="stat-value">
          {value}
          <span>{unit}</span>
        </h2>

        <p className="stat-subtitle">{subtitle}</p>
      </div>
    </div>
  )
}

export default StatCard