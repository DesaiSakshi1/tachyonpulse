export default function ChartSwitch({ chart, onChange }) {
  return (
    <div className="segments" role="group" aria-label="Show the graph as">
      <button aria-pressed={chart === 'points'} onClick={() => onChange('points')}>Points</button>
      <button aria-pressed={chart === 'bars'} onClick={() => onChange('bars')}>Bar graph</button>
    </div>
  )
}
