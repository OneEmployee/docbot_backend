require('dotenv').config();
const express = require('express');
const cors = require('cors');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');
const multer = require('multer');

const app = express();
const PORT = process.env.PORT || 5001;

app.use(cors({
  origin: '*',
  methods: ['GET', 'POST', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'x-api-key']
}));
app.use(express.json());

// ─── HEALTH CHECKS ────────────────────────────────────────────────────────
app.get('/', (req, res) => res.send("🚀 DocBot Backend is Active and Healthy!"));
app.get('/health', (req, res) => res.json({ status: "up", timestamp: new Date() }));


// ─── CONSTANTS & DIRECTORIES ────────────────────────────────────────────────
const LOCAL_VENV = path.join(__dirname, 'venv', 'bin', 'python3');
const VENV_PYTHON = fs.existsSync(LOCAL_VENV) ? LOCAL_VENV : (process.env.PYTHON_PATH || 'python3');
const OUTPUTS_DIR = path.join(__dirname, 'outputs');
const TEMP_DIR = path.join(__dirname, 'temp');
const UPLOADS_DIR = path.join(__dirname, 'uploads');

if (!fs.existsSync(OUTPUTS_DIR)) fs.mkdirSync(OUTPUTS_DIR, { recursive: true });
if (!fs.existsSync(TEMP_DIR)) fs.mkdirSync(TEMP_DIR, { recursive: true });
if (!fs.existsSync(UPLOADS_DIR)) fs.mkdirSync(UPLOADS_DIR, { recursive: true });

// Serve PDFs and Uploads WITHOUT auth (allow public downloads/access)
app.use('/outputs', express.static(OUTPUTS_DIR));
app.use('/uploads', express.static(UPLOADS_DIR));

// ─── AUTH MIDDLEWARE (after static file serving) ────────────────────────────
const X_API_KEY = process.env.X_API_KEY || 'docbot-secure-key-2025';

app.use((req, res, next) => {
  const userKey = req.headers['x-api-key'];
  if (userKey !== X_API_KEY) {
    return res.status(401).json({ error: "invalid x-api-key" });
  }
  next();
});

const OPENAI_API_KEY = process.env.OPENAI_API_KEY;

// ─── CLEANUP LOGIC ─────────────────────────────────────────────────────────
function cleanupOldPDFs() {
  try {
    const MAX_AGE_MS = 24 * 60 * 60 * 1000; // 24 hours
    const files = fs.readdirSync(OUTPUTS_DIR);
    files.forEach(file => {
      const filePath = path.join(OUTPUTS_DIR, file);
      const stats = fs.statSync(filePath);
      if (Date.now() - stats.mtimeMs > MAX_AGE_MS) {
        fs.unlinkSync(filePath);
      }
    });
    console.log("✅ Auto-cleanup: Removed old reports from outputs/");
  } catch (e) {
    console.error("Cleanup error:", e);
  }
}
cleanupOldPDFs();

// ─── PROMPT BUILDER ────────────────────────────────────────────────────────
const buildPrompt = (vals, pt) => `
Interpret these lab results for ${pt.name || 'a patient'} (${pt.age || 'N/A'} yrs, ${pt.gender || 'N/A'}).
Input Data: ${JSON.stringify(vals)}
Return ONLY a valid JSON object with these keys:
- overallStatus: "Good", "Borderline", or "Urgent"
- overallSummary: Detailed 3-line summary
- abnormalTests: array of {name, value, reference, status: "High"|"Low"|"Normal", significance}
- findings: array of {category, explanation, severity: "critical"|"warning"|"info", impact}
- nextSteps: array of 3 actionable steps
- lifestyle: array of 3 lifestyle/diet tips
- doctorNote: concise sentence to discuss with a clinician
`;
// ─── FILE UPLOAD SETUP ─────────────────────────────────────────────────────
const storage = multer.diskStorage({
  destination: (req, file, cb) => cb(null, UPLOADS_DIR),
  filename: (req, file, cb) => cb(null, Date.now() + '-' + file.originalname.replace(/\s/g, '_'))
});
const upload = multer({ storage });

app.post('/api/upload-profile', upload.single('profilePic'), (req, res) => {
  if (!req.file) return res.status(400).json({ error: 'No file uploaded' });
  const protocol = req.headers['x-forwarded-proto'] || req.protocol;
  const host = req.headers.host;
  const url = `${protocol}://${host}/uploads/${req.file.filename}`;
  res.json({ url });
});

// ─── API ENDPOINT ──────────────────────────────────────────────────────────

app.post('/api/interpret', async (req, res) => {
  const { vals, pt } = req.body;

  if (!vals || Object.keys(vals).length === 0) {
    return res.status(400).json({ error: "No lab values provided" });
  }

  try {
    // 1. CALL OPENAI (GPT-4o)
    const response = await fetch("https://api.openai.com/v1/chat/completions", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${OPENAI_API_KEY}`
      },
      body: JSON.stringify({
        model: "gpt-4o",
        messages: [
          { role: "system", content: "You are DocBot, a compassionate AI medical report interpreter. Always return valid JSON." },
          { role: "user", content: buildPrompt(vals, pt) }
        ],
        response_format: { type: "json_object" }
      })
    });

    const data = await response.json();
    if (!response.ok) {
      console.error("OpenAI API Error:", data);
      return res.status(response.status).json({ error: data.error?.message || "Internal Server Error" });
    }

    const aiReport = JSON.parse(data.choices[0].message.content);

    // 2. CONSTRUCT DATA FOR PDF
    const timestamp = Date.now();
    const safeName = (pt.name || "Patient").replace(/[^a-zA-Z0-9]/g, "_");
    const pdfFilename = `${timestamp}_${safeName}.pdf`;
    const pdfPath = path.join(OUTPUTS_DIR, pdfFilename);

    const combinedData = {
      patient: {
        name: pt.name || "Patient",
        age: pt.age,
        gender: pt.gender,
        date: pt.date || new Date().toISOString().split('T')[0],
        pid: `PID-${timestamp}`
      },
      lab_data: { 
          physical: { bmi: vals.bmi, weight: vals.weight, height: vals.height },
          vitals: { bp_systolic: vals.sbp, bp_diastolic: vals.dbp, pulse: vals.pulse },
          labs: vals 
      },
      ai_report: aiReport
    };

    // 3. GENERATE PDF VIA PYTHON CLI
    const pythonOutput = await new Promise((resolve, reject) => {
      const py = spawn(VENV_PYTHON, [
        path.join(__dirname, 'generate_docbot_pdf.py'),
        '--data', JSON.stringify(combinedData),
        '--output', pdfPath
      ]);

      let out = "";
      let err = "";

      py.stdout.on('data', d => out += d.toString());
      py.stderr.on('data', d => err += d.toString());

      py.on('close', code => {
        if (code === 0) resolve(out.trim());
        else reject(new Error(err || `Python exited with code ${code}`));
      });
    });

    console.log(`✅ PDF Generated: ${pythonOutput}`);

    // 4. RETURN SYNCED RESPONSE
    res.json({ 
        report: aiReport, 
        pdfFilename: pdfFilename 
    });

  } catch (error) {
    console.error("Server Error:", error);
    res.status(500).json({ error: "Failed to generate report: " + error.message });
  }
});

app.listen(PORT, () => {
  console.log(`🚀 DocBot Backend ready on http://localhost:${PORT}`);
});
