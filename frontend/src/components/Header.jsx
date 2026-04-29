import { useState, useEffect } from 'react'
import styles from './Header.module.css'

export default function Header() {
  const [scrolled, setScrolled] = useState(false)

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20)
    window.addEventListener('scroll', onScroll)
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  return (
    <header className={`${styles.header} ${scrolled ? styles.scrolled : ''}`}>
      <div className={styles.inner}>
        <a href="#" className={styles.logo}>
          <span className={styles.logoIcon}>⚡</span>
          <span className={styles.logoText}>
            Resume<span className={styles.accent}>AI</span>
          </span>
        </a>

        <nav className={styles.nav}>
          {[
            { href: '#analyze', label: 'Analyse' },
            { href: '#rank',    label: 'Rank' },
            { href: '#metrics', label: 'Metrics' },
          ].map(({ href, label }) => (
            <a key={href} href={href} className={styles.navLink}>{label}</a>
          ))}
        </nav>

        <span className={styles.badge}>Research System v1.0</span>
      </div>
    </header>
  )
}
