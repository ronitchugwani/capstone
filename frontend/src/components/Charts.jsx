import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const componentColors = ["#117554", "#1d5fd0", "#d97904", "#b42318"];

function Charts({ components, principleDistribution }) {
  const componentData = Object.entries(components || {}).map(([key, value]) => ({
    name: key,
    score: Number(value) || 0,
  }));

  const principleData = Object.entries(principleDistribution || {}).map(([key, value]) => ({
    principle: key,
    count: Number(value) || 0,
  }));

  return (
    <div className="chart-grid">
      <article className="card chart-card">
        <div className="section-heading">
          <h3>Transparency Components</h3>
          <span className="section-note">C, S, V, G score breakdown</span>
        </div>
        {componentData.length > 0 ? (
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={componentData} barCategoryGap={28}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8eef5" />
              <XAxis dataKey="name" axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} axisLine={false} tickLine={false} />
              <Tooltip />
              <Bar dataKey="score" radius={[14, 14, 0, 0]}>
                {componentData.map((entry, index) => (
                  <Cell key={entry.name} fill={componentColors[index % componentColors.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <p className="muted-text">No component data available.</p>
        )}
      </article>

      <article className="card chart-card">
        <div className="section-heading">
          <h3>Principle Distribution</h3>
          <span className="section-note">Sentence counts by SEBI principle</span>
        </div>
        {principleData.length > 0 ? (
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={principleData} barCategoryGap={18}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8eef5" />
              <XAxis dataKey="principle" axisLine={false} tickLine={false} />
              <YAxis axisLine={false} tickLine={false} />
              <Tooltip />
              <Bar dataKey="count" fill="#174ea6" radius={[14, 14, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <p className="muted-text">No principle distribution available.</p>
        )}
      </article>
    </div>
  );
}

export default Charts;
