import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import axios from 'axios'
import toast from 'react-hot-toast'
import { motion, AnimatePresence } from 'framer-motion'
import s from './Shared.module.css'
import RankTable from './RankTable'

export default function RankSection() {
  const [files,   setFiles]   = useState([])
  const [jdText,  setJdText]  = useState('')
  const [skills,  setSkills]  = useState('')
  const [years,   setYears]   = useState('')
  const [edu,     setEdu]     = useState('bachelors')
  const [loading, setLoading] = useState(false)
  const [ranked,  setRanked]  = useState(null)

  const onDrop = useCallback((accepted) => {
    setFiles(prev => {
      const names = new Set(prev.map(f => f.name))
      const fresh = accepted.filter(f => !names.has(f.name))
      const next  = [...prev, ...fresh]
      toast.success(`${next.length} file(s) loaded`)
      return next
    })
    setRanked(null)
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'], 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'], 'text/plain': ['.txt'] },
    multiple: true,
  })

  const removeFile = (name) => setFiles(fs => fs.filter(f => f.name !== name))

  const rankAll = async () => {
    if (!files.length) return toast.error('Please upload at least one resume.')
    if (!jdText)       return toast.error('Please paste a job description.')

    setLoading(true)
    setRanked(null)
    try {
      const form = new FormData()
      files.forEach(f => form.append('resumes[]', f))
      form.append('jd_text',            jdText)
      form.append('required_skills',    skills)
      form.append('required_years',     years || '0')
      form.append('required_education', edu)

      const { data } = await axios.post('/rank', form)
      setRanked(data.ranked_candidates)
      toast.success(`Ranked ${data.total} candidate(s)!`)
    } catch (err) {
      toast.error(err.response?.data?.error || 'Server error – is Flask running?')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className={`${s.sectionWrap} ${s.altBg}`} id="rank">
      <div className="container">
        <div className={s.sectionHeader}>
          <div className={s.tag}>Feature 4c</div>
          <h2 className={s.sectionTitle}>Comparative Candidate Ranking</h2>
          <p className={s.sectionSub}>Upload multiple resumes for side-by-side ranked comparison.</p>
        </div>

        {/* Input panel */}
        <div className={s.card} style={{ marginBottom: 28 }}>
          <div className={s.twoCol}>
            {/* Drop zone */}
            <div>
              <div
                {...getRootProps()}
                className={`${s.dropzone} ${isDragActive ? s.dropzoneActive : ''}`}
                style={{ marginBottom: 0 }}
              >
                <input {...getInputProps()} />
                <div className={s.dropIcon}>📂</div>
                <p className={s.dropText}>Drop multiple resumes here</p>
                <button type="button" className={s.browseBtn}>Browse Files</button>
              </div>

              {files.length > 0 && (
                <div className={s.fileList} style={{ marginTop: 12 }}>
                  {files.map(f => (
                    <span key={f.name} className={s.fileTag}
                      title="Click to remove"
                      style={{ cursor: 'pointer' }}
                      onClick={() => removeFile(f.name)}
                    >
                      📄 {f.name} ✕
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* JD + options */}
            <div>
              <div className={s.formGroup}>
                <label className={s.label}>Job Description</label>
                <textarea className={s.textarea} rows={5}
                  placeholder="Paste the job description…"
                  value={jdText} onChange={e => setJdText(e.target.value)} />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div className={s.formGroup}>
                  <label className={s.label}>Required Skills</label>
                  <input className={s.input} placeholder="Python, SQL…"
                    value={skills} onChange={e => setSkills(e.target.value)} />
                </div>
                <div className={s.formGroup}>
                  <label className={s.label}>Years Exp.</label>
                  <input className={s.input} type="number" min="0" step="0.5"
                    placeholder="3" value={years} onChange={e => setYears(e.target.value)} />
                </div>
              </div>
              <div className={s.formGroup}>
                <label className={s.label}>Min. Education</label>
                <select className={s.select} value={edu} onChange={e => setEdu(e.target.value)}>
                  <option value="diploma">Diploma</option>
                  <option value="bachelors">Bachelors</option>
                  <option value="masters">Masters</option>
                  <option value="phd">PhD</option>
                </select>
              </div>
              <button className={s.btnPrimary} onClick={rankAll} disabled={loading}>
                {loading ? '⏳ Ranking…' : '🏆 Rank All Candidates'}
              </button>
            </div>
          </div>
        </div>

        {/* Results */}
        <AnimatePresence>
          {loading && (
            <motion.div key="rl" className={`${s.card} ${s.loaderCard}`}
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
              <div className={s.spinner} />
              Ranking {files.length} candidate(s)…
            </motion.div>
          )}
          {!loading && ranked && (
            <motion.div key="rt"
              initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}>
              <RankTable candidates={ranked} />
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </section>
  )
}
