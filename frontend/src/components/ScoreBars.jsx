import { useEffect, useRef } from 'react'
import styles from './ScoreBars.module.css'

const BARS = [
  { key: 'cosine_score',     label: 'Cosine Similarity', cls: styles.cosine },
  { key: 'skills_score',     label: 'Skills Match',      cls: styles.skills },
  { key: 'experience_score', label: 'Experience',        cls: styles.exp    },
  { key: 'education_score',  label: 'Education',         cls: styles.edu    },
]

export default function ScoreBars({ scores = {} }) {
  const barRefs = useRef({})

  useEffect(() => {
    const timeout = setTimeout(() => {
      BARS.forEach(({ key }) => {
        const el = barRefs.current[key]
        if (el) el.style.width = `${Math.round((scores[key] || 0) * 100)}%`
      })
    }, 100)
    return () => clearTimeout(timeout)
  }, [scores])

  return (
    <div className={styles.bars}>
      {BARS.map(({ key, label, cls }) => {
        const pct = Math.round((scores[key] || 0) * 100)
        return (
          <div key={key} className={styles.row}>
            <span className={styles.rowLabel}>{label}</span>
            <div className={styles.track}>
              <div
                ref={el => (barRefs.current[key] = el)}
                className={`${styles.fill} ${cls}`}
                style={{ width: 0 }}
              />
            </div>
            <span className={styles.rowVal}>{pct}%</span>
          </div>
        )
      })}
    </div>
  )
}
