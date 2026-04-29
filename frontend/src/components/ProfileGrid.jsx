import styles from './ProfileGrid.module.css'

function Pill({ text, variant = 'default' }) {
  return <span className={`${styles.pill} ${styles[variant]}`}>{text}</span>
}

function PillList({ items, variant }) {
  if (!items || items.length === 0) return <span className={styles.empty}>—</span>
  return (
    <div className={styles.pillList}>
      {items.slice(0, 12).map((item, i) => (
        <Pill key={i} text={item} variant={variant} />
      ))}
      {items.length > 12 && <span className={styles.more}>+{items.length - 12} more</span>}
    </div>
  )
}

function Item({ label, children }) {
  return (
    <div className={styles.item}>
      <div className={styles.itemLabel}>{label}</div>
      <div className={styles.itemValue}>{children}</div>
    </div>
  )
}

export default function ProfileGrid({ profile = {}, metadata = {} }) {
  const contact = profile.contact || {}

  return (
    <div>
      {/* Candidate info bar */}
      <div className={styles.infoBar}>
        <div className={styles.avatar}>
          {(profile.name || '?').charAt(0).toUpperCase()}
        </div>
        <div>
          <div className={styles.candidateName}>{profile.name || 'Unknown'}</div>
          <div className={styles.contactLine}>
            {contact.email && <span>✉ {contact.email}</span>}
            {contact.phone && <span>📞 {contact.phone}</span>}
            {metadata.format && <span className={styles.badge}>{metadata.format?.toUpperCase()}</span>}
            {metadata.page_count && <span className={styles.muted}>{metadata.page_count} page(s)</span>}
          </div>
        </div>
      </div>

      {/* Entity grid */}
      <div className={styles.grid}>
        <Item label="🎓 Education">
          <PillList items={profile.education} variant="edu" />
        </Item>
        <Item label="💼 Experience">
          <PillList items={profile.experience} variant="exp" />
        </Item>
        <Item label="⚙️ Skills">
          <PillList items={profile.skills} variant="skill" />
        </Item>
        <Item label="🏅 Certifications">
          <PillList items={profile.certifications} variant="cert" />
        </Item>
      </div>
    </div>
  )
}
