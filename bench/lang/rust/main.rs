//! The same small kernels as ../blood/main.blood. Prints `name microseconds checksum`.
use std::{collections::HashMap, fmt::Write, hint::black_box, time::Instant};

fn next(x: &mut u64) -> u64 {
    *x ^= *x << 13;
    *x ^= *x >> 7;
    *x ^= *x << 17;
    *x
}

fn sort_kernel() -> u64 {
    let mut x = 88172645463325252;
    let mut v: Vec<u64> = (0..2_000_000).map(|_| next(&mut x)).collect();
    v.sort();
    v[1000] ^ v[1_000_000]
}

fn map_kernel() -> u64 {
    let mut x = 88172645463325252;
    let mut m = HashMap::new();
    for i in 0..1_000_000u64 {
        m.insert(next(&mut x) % 700_000, i);
    }
    (0..1_000_000u64).filter(|k| m.contains_key(k)).count() as u64
}

fn words_kernel() -> u64 {
    let mut x = 88172645463325252;
    let mut s = String::new();
    for _ in 0..1_000_000 {
        write!(s, "w{} ", next(&mut x) % 50_000).unwrap();
    }
    // Owned words and two lookups per word, like the Blood version.
    let words: Vec<String> = s.split(' ').map(str::to_owned).collect();
    let mut m: HashMap<String, u64> = HashMap::new();
    for w in &words {
        if w.is_empty() {
            continue;
        }
        let n = m.get(w).copied().unwrap_or(0);
        m.insert(w.clone(), n + 1);
    }
    m.len() as u64
}

fn matrix_kernel() -> u64 {
    let n = 400;
    let (a, b, mut c) = (vec![1.5f64; n * n], vec![2.0f64; n * n], vec![0.0f64; n * n]);
    for i in 0..n {
        for k in 0..n {
            let f = a[i * n + k];
            for j in 0..n {
                c[i * n + j] += f * b[k * n + j];
            }
        }
    }
    c[n + 1] as u64
}

fn fib(n: u64) -> u64 {
    if n < 2 { n } else { fib(n - 1) + fib(n - 2) }
}

fn main() {
    let kernels: [(&str, fn() -> u64); 5] = [
        ("sort", sort_kernel),
        ("map", map_kernel),
        ("words", words_kernel),
        ("matrix", matrix_kernel),
        ("fib", || fib(black_box(38))),
    ];
    for (name, kernel) in kernels {
        let t = Instant::now();
        let r = black_box(kernel());
        println!("{name} {} {r}", t.elapsed().as_micros());
    }
}
