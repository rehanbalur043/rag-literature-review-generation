export default function ConfidenceBadge({ score }: { score: number }) {
  const pct = Math.round(score * 100)
  const cls = pct >= 75 ? 'badge-green' : pct >= 50 ? 'badge-yellow' : 'badge-red'
  const label = pct >= 75 ? 'High' : pct >= 50 ? 'Medium' : 'Low'
  return (
    <span className={cls}>
      {label} confidence · {pct}%
    </span>
  )
}