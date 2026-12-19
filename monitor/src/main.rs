// One line per sample on stdin: Unix seconds, CPU %, RSS MiB, FPS (-1 if unavailable).
use std::{
    collections::VecDeque,
    fs::{self, OpenOptions},
    io::{self, BufRead, Write},
    path::Path,
};

#[derive(Default)]
struct Window {
    fps: VecDeque<f64>,
    samples: u64,
    drops: u64,
    peak: f64,
}

impl Window {
    fn record(&mut self, ram: f64, fps: f64) -> bool {
        self.samples += 1;
        self.peak = self.peak.max(ram);
        if fps <= 0.0 {
            return false;
        }
        let mut sorted: Vec<_> = self.fps.iter().copied().collect();
        sorted.sort_by(f64::total_cmp);
        let drop = sorted.len() >= 5 && fps < sorted[sorted.len() / 2] * 0.7;
        self.drops += u64::from(drop);
        if self.fps.len() == 20 {
            self.fps.pop_front();
        }
        self.fps.push_back(fps);
        drop
    }
}

fn rotate(dir: &Path, day: u64) -> io::Result<()> {
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let name = entry.file_name();
        if let Some(n) = name
            .to_str()
            .and_then(|s| s.strip_prefix("samples-"))
            .and_then(|s| s.strip_suffix(".csv"))
            .and_then(|s| s.parse::<u64>().ok())
        {
            if day.saturating_sub(n) >= 30 {
                fs::remove_file(entry.path())?;
            }
        }
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let dir = std::env::args_os()
        .nth(1)
        .ok_or(io::ErrorKind::InvalidInput)?;
    let dir = Path::new(&dir);
    fs::create_dir_all(dir)?;
    let mut window = Window::default();
    let mut current = None;
    for line in io::stdin().lock().lines() {
        let line = line?;
        let fields: Vec<_> = line.split_whitespace().collect();
        let [stamp, cpu, ram, fps] = fields.as_slice() else {
            continue;
        };
        let (Ok(t), Ok(c), Ok(r), Ok(f)) = (
            stamp.parse::<u64>(),
            cpu.parse::<f64>(),
            ram.parse::<f64>(),
            fps.parse::<f64>(),
        ) else {
            continue;
        };
        if ![c, r, f].iter().all(|v| v.is_finite()) || c < 0. || r < 0. || (f < 0. && f != -1.) {
            continue;
        }
        let day = t / 86400;
        if current != Some(day) {
            rotate(dir, day)?;
            current = Some(day);
        }
        let drop = window.record(r, f);
        let mut file = OpenOptions::new()
            .append(true)
            .create(true)
            .open(dir.join(format!("samples-{day}.csv")))?;
        if file.metadata()?.len() == 0 {
            writeln!(file, "unix,cpu_pct,rss_mib,fps,drop")?;
        }
        writeln!(file, "{t},{c},{r},{f},{drop}")?;
        println!(
            "{{\"stamp\":{t},\"samples\":{},\"drops\":{},\"peak_mib\":{:.1},\"drop\":{drop}}}",
            window.samples, window.drops, window.peak
        );
        io::stdout().flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn decline_and_recovery() {
        let mut w = Window::default();
        for _ in 0..5 {
            assert!(!w.record(20., 100.));
        }
        assert!(!w.record(23., -1.));
        assert!(w.record(21., 69.));
        assert!(!w.record(20., 100.));
        assert_eq!((w.drops, w.peak), (1, 23.));
    }
}
