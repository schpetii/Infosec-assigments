use std::env;
use std::fs;
use std::io::{self, BufRead, Read, Write};
use std::os::unix::fs::PermissionsExt;
use std::path::Path;
use std::process;
use std::time::UNIX_EPOCH;

fn compute_crc32(bytes: &[u8]) -> u32 {
    // simple bitwise CRC32 (IEEE 802.3 / PKZIP) implementation without table
    let mut crc: u32 = 0xFFFFFFFF;
    for &b in bytes {
        crc ^= b as u32;
        for _ in 0..8 {
            if crc & 1 != 0 {
                crc = (crc >> 1) ^ 0xEDB88320;
            } else {
                crc >>= 1;
            }
        }
    }
    !crc
}

fn load_malicious_crcs() -> io::Result<Option<Vec<u32>>> {
    let name = "malicious.txt";
    if !Path::new(name).exists() {
        return Ok(None);
    }
    let mut s = String::new();
    fs::File::open(name)?.read_to_string(&mut s)?;
    let mut list = Vec::new();
    for line in s.lines() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        // accept hex (with optional 0x) or decimal
        let mut parsed = None;
        if let Some(stripped) = line.strip_prefix("0x") {
            if let Ok(v) = u32::from_str_radix(stripped, 16) {
                parsed = Some(v);
            }
        }
        if parsed.is_none() {
            if let Ok(v) = u32::from_str_radix(line, 16) {
                parsed = Some(v);
            }
        }
        if parsed.is_none() {
            if let Ok(v) = line.parse::<u32>() {
                parsed = Some(v);
            }
        }
        if let Some(v) = parsed {
            list.push(v);
        }
    }
    Ok(Some(list))
}

fn parse_args(s: &str) -> Vec<String> {
    let mut args = Vec::new();
    let mut cur = String::new();
    let mut chars = s.chars().peekable();
    let mut in_single = false;
    let mut in_double = false;

    while let Some(&ch) = chars.peek() {
        match ch {
            '\\' => {
                chars.next();
                if let Some(next) = chars.next() {
                    cur.push(next);
                }
            }
            '\'' if !in_double => {
                in_single = !in_single;
                chars.next();
            }
            '"' if !in_single => {
                in_double = !in_double;
                chars.next();
            }
            c if c.is_whitespace() && !in_single && !in_double => {
                if !cur.is_empty() {
                    args.push(cur.clone());
                    cur.clear();
                }
                chars.next();
            }
            _ => {
                cur.push(ch);
                chars.next();
            }
        }
    }
    if !cur.is_empty() {
        args.push(cur);
    }
    args
}

fn split_commands_line(line: &str) -> Vec<String> {
    // split on semicolons that are not in quotes
    let mut out = Vec::new();
    let mut cur = String::new();
    let mut in_single = false;
    let mut in_double = false;
    let mut chars = line.chars().peekable();
    while let Some(ch) = chars.next() {
        match ch {
            '\'' if !in_double => {
                in_single = !in_single;
                cur.push(ch);
            }
            '"' if !in_single => {
                in_double = !in_double;
                cur.push(ch);
            }
            ';' if !in_single && !in_double => {
                if !cur.trim().is_empty() {
                    out.push(cur.trim().to_string());
                }
                cur.clear();
            }
            _ => cur.push(ch),
        }
    }
    if !cur.trim().is_empty() {
        out.push(cur.trim().to_string());
    }
    out
}

fn get_symlink_metadata<P: AsRef<Path>>(p: P) -> io::Result<fs::Metadata> {
    fs::symlink_metadata(p.as_ref())
}

fn run_cat(args: &[String]) -> io::Result<()> {
    if args.is_empty() {
        // read from stdin
        let mut buffer = String::new();
        io::stdin().read_to_string(&mut buffer)?;
        print!("{}", buffer);
        return Ok(());
    }

    for p in args {
        let path = Path::new(p);

        match get_symlink_metadata(path) {
            Ok(meta) => {
                if meta.file_type().is_symlink() {
                    eprintln!("cat: refusing to open symlink '{}'", p);
                    continue;
                }
            }
            Err(e) => {
                eprintln!("cat: cannot stat '{}': {}", p, e);
                continue;
            }
        }

        let malicious = match load_malicious_crcs() {
            Ok(m) => m,
            Err(_) => None,
        };

        if let Some(ref list) = malicious {
            let fname = path
                .file_name()
                .map(|os| os.to_string_lossy().into_owned())
                .unwrap_or_else(|| p.clone());
            let mut blocked = false;
            let crc = compute_crc32(fname.as_bytes());
            for entry in list.iter() {
                if *entry == crc {
                    blocked = true;
                    break;
                }
            }
            if blocked {
                eprintln!("cat: blocked malicious file '{}'", p);
                continue;
            }
        }

        let mut f = match fs::File::open(path) {
            Ok(f) => f,
            Err(e) => {
                eprintln!("cat: cannot open '{}': {}", p, e);
                continue;
            }
        };
        let mut buf = String::new();
        f.read_to_string(&mut buf)?;
        print!("{}", buf);
    }
    Ok(())
}

fn run_echo(args: &[String]) {
    let mut newline = true;
    let mut i = 0;
    if !args.is_empty() && args[0] == "-n" {
        newline = false;
        i = 1;
    }
    let out = args[i..].join(" ");
    if newline {
        println!("{}", out);
    } else {
        print!("{}", out);
        io::stdout().flush().ok();
    }
}

fn perms_to_string(mode: u32) -> String {
    let mut s = String::new();
    s.push(if mode & 0o400 != 0 { 'r' } else { '-' });
    s.push(if mode & 0o200 != 0 { 'w' } else { '-' });
    s.push(if mode & 0o100 != 0 { 'x' } else { '-' });
    s.push(if mode & 0o040 != 0 { 'r' } else { '-' });
    s.push(if mode & 0o020 != 0 { 'w' } else { '-' });
    s.push(if mode & 0o010 != 0 { 'x' } else { '-' });
    s.push(if mode & 0o004 != 0 { 'r' } else { '-' });
    s.push(if mode & 0o002 != 0 { 'w' } else { '-' });
    s.push(if mode & 0o001 != 0 { 'x' } else { '-' });
    s
}

fn run_ls(args: &[String]) -> io::Result<()> {
    let mut long = false;
    let mut paths: Vec<String> = Vec::new();
    for a in args {
        if a == "-l" {
            long = true;
        } else {
            paths.push(a.clone());
        }
    }
    if paths.is_empty() {
        paths.push(String::from("."));
    }
    for p in &paths {
        let path = Path::new(p);
        if path.is_dir() {
            let entries = fs::read_dir(path)?;
            if paths.len() > 1 {
                println!("{}:", p);
            }
            for entry in entries {
                let entry = entry?;
                let name = entry.file_name().to_string_lossy().into_owned();
                if long {
                    let meta = entry.metadata()?;
                    let mode = meta.permissions().mode();
                    let t = if meta.is_dir() { 'd' } else { '-' };
                    let perm = perms_to_string(mode);
                    let size = meta.len();
                    println!("{}{} {:>8} {}", t, perm, size, name);
                } else {
                    println!("{}", name);
                }
            }
        } else if path.exists() {
            if long {
                let meta = fs::metadata(path)?;
                let mode = meta.permissions().mode();
                let t = if meta.is_dir() { 'd' } else { '-' };
                let perm = perms_to_string(mode);
                let size = meta.len();
                println!("{}{} {:>8} {}", t, perm, size, p);
            } else {
                println!("{}", p);
            }
        } else {
            eprintln!("ls: cannot access '{}': No such file or directory", p);
        }
    }
    Ok(())
}

fn run_stat(args: &[String]) -> io::Result<()> {
    if args.is_empty() {
        eprintln!("stat: missing operand");
        return Ok(());
    }
    for p in args {
        let path = Path::new(p);
        match get_symlink_metadata(path) {
            Ok(meta) => {
                println!("  File: {}", p);
                println!("  Size: {}", meta.len());
                let mode = meta.permissions().mode();
                println!("  Mode: {:o} ({})", mode & 0o7777, perms_to_string(mode));
                println!(
                    "  Type: {}",
                    if meta.file_type().is_symlink() {
                        "symlink"
                    } else if meta.is_dir() {
                        "directory"
                    } else {
                        "regular file"
                    }
                );
                if let Ok(m) = meta.modified() {
                    if let Ok(dur) = m.duration_since(UNIX_EPOCH) {
                        println!("  Modified: {}s since epoch", dur.as_secs());
                    }
                }
                println!();
            }
            Err(e) => {
                eprintln!("stat: cannot stat '{}': {}", p, e);
            }
        }
    }
    Ok(())
}

fn run_cd(args: &[String]) {
    if args.is_empty() {
        return;
    }
    let target = Path::new(&args[0]).to_path_buf();
    if let Err(e) = env::set_current_dir(&target) {
        eprintln!("cd: {}: {}", target.display(), e);
    }
}

fn run_pwd() {
    match env::current_dir() {
        Ok(p) => println!("{}", p.display()),
        Err(e) => eprintln!("pwd: {}", e),
    }
}

fn contains_forbidden_token(s: &str) -> bool {
    s.to_lowercase().contains("flag")
}

fn execute_command(cmdline: &str) -> bool {
    let line = cmdline.trim();
    if line.is_empty() {
        return false;
    }
    if contains_forbidden_token(line) {
        eprintln!("input rejected: contains forbidden token");
        return false;
    }
    // remove comments starting with #
    let mut cleaned = String::new();
    let mut in_single = false;
    let mut in_double = false;
    let mut chars = line.chars().peekable();
    while let Some(ch) = chars.next() {
        if ch == '\'' && !in_double {
            in_single = !in_single;
            cleaned.push(ch);
            continue;
        } else if ch == '"' && !in_single {
            in_double = !in_double;
            cleaned.push(ch);
            continue;
        } else if ch == '#' && !in_single && !in_double {
            break; // comment
        } else {
            cleaned.push(ch);
        }
    }

    let args = parse_args(&cleaned);
    if args.is_empty() {
        return false;
    }

    let cmd = &args[0];
    let rest = &args[1..];

    match cmd.as_str() {
        "cat" => {
            if let Err(e) = run_cat(rest) {
                eprintln!("cat: {}", e);
            }
        }
        "echo" => {
            run_echo(rest);
        }
        "ls" => {
            if let Err(e) = run_ls(rest) {
                eprintln!("ls: {}", e);
            }
        }
        "stat" => {
            if let Err(e) = run_stat(rest) {
                eprintln!("stat: {}", e);
            }
        }
        "pwd" => run_pwd(),
        "cd" => run_cd(rest),
        "exit" => {
            let code = rest.get(0).and_then(|s| s.parse::<i32>().ok()).unwrap_or(0);
            process::exit(code);
        }
        other => {
            eprintln!("unknown command: {}", other);
        }
    }
    false
}

fn run_reader<R: BufRead>(reader: R) {
    for line_res in reader.lines() {
        match line_res {
            Ok(line) => {
                let cmds = split_commands_line(&line);
                for c in cmds {
                    execute_command(&c);
                }
            }
            Err(e) => {
                eprintln!("read error: {}", e);
            }
        }
    }
}

fn main() {
    let stdin = io::stdin();
    let handle = stdin.lock();
    run_reader(handle);
}