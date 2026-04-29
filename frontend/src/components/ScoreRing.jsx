import { useEffect, useRef, useState } from 'react'
import styles from './ScoreRing.module.css'

const RADIUS = 52
const CIRC   = 2 * Math.PI * RADIUS   // ≈ 326.7

function getColour(score) {
  if (score >= 0.70) return '#00c98b'
  if (score >= 0.40) return '#ffb347'
  return '#ff5e57'
}

export default function ScoreRing({ score = 0 }) {
  const [displayed, setDisplayed] = useState(0)
  const raf = useRef(null)

  useEffect(() => {
    const target = Math.round(score * 100)
    let current  = 0
    const step = () => {
      current = Math.min(current + 2, target)
      setDisplayed(current)
      if (current < target) raf.current = requestAnimationFrame(step)
    }
    raf.current = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf.current)
  }, [score])

  const offset  = CIRC - (score * CIRC)
  const colour  = getColour(score)
  const label   = score >= 0.70 ? 'Strong Match' : score >= 0.40 ? 'Moderate' : 'Weak Match'

  return (
    <div className={styles.ring}>
      <svg viewBox="0 0 120 120" width="130" height="130">
        <circle className={styles.bg}  cx="60" cy="60" r={RADIUS} />
        <circle
          className={styles.val}
          cx="60" cy="60" r={RADIUS}
          stroke={colour}
          style={{ strokeDashoffset: offset }}
        />
      </svg>
      <div className={styles.label}>
        <span className={styles.pct}>{displayed}%</span>
        <small className={styles.sub}>{label}</small>
      </div>
    </div>
  )
}
