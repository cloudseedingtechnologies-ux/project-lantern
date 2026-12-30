"""Rebuild the source-only Cobalt patch deterministically on the pinned text."""
import difflib
import hashlib
import json
from pathlib import Path
import sys

PIN = "d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7"
NAME = "gpu_v72_3/lantern_v72_3_gpu.cu"
HOST = ("lantern_report.hpp","lantern_v73_host.hpp","lantern_accuracy.cpp","lantern_report.cpp")

def sha(b):
    return hashlib.sha256(b).hexdigest()

def write(p,b):
    with p.open('xb') as out: out.write(b)
    if p.read_bytes()!=b: raise ValueError("write verification")

def generate(source,directory):
    b=Path(source).read_bytes()
    if sha(b)!=PIN: raise ValueError("wrong original version")
    root=Path(directory)
    root.mkdir(mode=0o700)
    (root/"gpu_v72_3").mkdir(mode=0o700)
    old=b.decode("utf-8").splitlines(keepends=True)
    edits=[]
    def change(a,b,s=""):
        if s: s=s.strip("\n")+"\n"
        if not (0<a<=b<=len(old)) or (edits and a<=edits[-1][1]):
            raise ValueError("overlapping edits")
        edits.append((a,b,s))
    change(51,51,'#include "lantern_v73_host.hpp"\nnamespace lr = lantern_report;\n')
    change(1773,1773,"// Host driver. Descriptive FP64 statistics do not decide accuracy.")
    change(1781,1781,"bool load_rkv1(const std::string& path, RkvFile& r, bool report_mode=false) {")
    change(1792,1792,"""  if (r.D != 64 || r.H_kv == 0 || (r.H_q % r.H_kv) != 0) return false;
  if (report_mode) {
    const auto start = ifs.tellg();
    ifs.seekg(0, std::ios::end);
    const auto size = ifs.tellg();
    if (!ifs || size < std::streampos(0) || !lr::header_ok(hdr, uint64_t(std::streamoff(size)))) return false;
    ifs.seekg(start);
    if (!ifs) return false;
  }""")
    change(1799,1799,"""  if (!ifs) return false;
  if (!report_mode) return true;
  return ifs.peek() == std::char_traits<char>::eof() && ifs.eof() && !ifs.bad();""")
    change(1802,1804,"""void descriptive_masses(const uint16_t* Q_h, const uint16_t* K_hk, int T,
                         double& out_sink_mass, double& out_entropy) {""")
    change(1818,1819,"  double smass = 0.0, ent = 0.0;")
    change(1822,1822)
    change(1825,1825)
    change(1827,1830)
    change(1935,1935,"""  lr::Ledger reports;
  lr::Counts g1_f64, g1_b16;
  lr::Comparator comparison;
  int case_number = -1;""")
    change(1946,1947)
    change(1949,1949,"""  for (const auto& ac : fp64_cases) {
    ++case_number;""")
    change(1955,1955)
    # Keep the previous CPU comparator invocation and every vector-selection step.
    change(1980,1980,"        lr::CpuEvents cpu_events;")
    change(1984,1984)
    change(1987,1987)
    change(1988,1988,"""          if (fb != 0) {
            cpu_events.start_refinement();""")
    change(1993,1993,"""              cpu_events.produced_refinement();
              CertBudgetB5 br{};""")
    change(1996,1996,"""                cpu_events.accepted_refinement();
                final_cert = true;""")
    change(2003,2016,"""        comparison.add(cpu_ok, c_z, final_cert, final_z.data());
        lr::g1_fp64(reports, g1_f64, case_number, ac, fmt, fb, h_t2, cpu_events,
                    final_cert, final_z.data());""")
    change(2055,2056,"""  for (const auto& atk : bf16_attacks) {
    ++case_number;""")
    change(2076,2077)
    change(2080,2080)
    change(2085,2095,"""      int current_poison = -1;
      cuda_chk(cudaMemcpy(&current_poison, ws.d_head_poison, sizeof(int), cudaMemcpyDeviceToHost), "report-poison");
      lr::g1_bf16(reports, g1_b16, case_number, atk, fmt, ho, current_poison, pool.P);""")
    change(2101,2119,r"""  const int status = lr::finish_g1(out_json, prop.name, reports, g1_f64, g1_b16,
                                   comparison, fp64_cases.size(), bf16_attacks.size());
  std::printf("V72.3 G1 report status=%d %s\n", status, reports.counts().json().c_str());
  return status;""")
    change(2130,2139,"""  if (rkv_paths.empty() || deliv_fmt < 0 || deliv_fmt > 2) return 2;
  lr::Ledger reports;
  std::vector<std::string> files;
  std::size_t expected_heads = 0;""")
    change(2142,2143)
    change(2147,2147,"    if (!load_rkv1(rkv_paths[fi], rf, true)) {")
    change(2151,2151,"""    const std::string fname = rkv_paths[fi].substr(rkv_paths[fi].find_last_of('/') + 1);
    if (bench_batch_seqs > 0 && iters > 0) {
      size_t b = size_t(bench_batch_seqs);
      const size_t per_seq = size_t(rf.H_kv) * (256U * size_t(rf.T) + 8192U * size_t(rf.cold_pages));
      while (b > 1 && b > (2048ULL * 1024ULL * 1024ULL) / per_seq) b /= 2;
      if (b * rf.H_q > 65535U) return 2;
    }
    const auto rkv_sha = lr::rkv_hash(rf);
    expected_heads += rf.H_q;
    const double t_seal0 = now_us();""")
    change(2181,2181,"""    std::vector<int> current_poison(pool.H_q, -1);
    cuda_chk(cudaMemcpy(current_poison.data(), ws.d_head_poison, current_poison.size()*sizeof(int),
                        cudaMemcpyDeviceToHost), "report-poison");""")
    change(2195,2195,"""    int f_s0 = 0, f_s1 = 0;
    lr::Counts file_counts;""")
    change(2197,2197,"    double f_mean_ent = 0.0, f_mean_sink = 0.0;")
    change(2200,2200)
    change(2202,2206,"""      double sm = 0.0, ent = 0.0;
      descriptive_masses(rf.Q_bf16.data() + size_t(h) * 64U,
                         rf.K_bf16.data() + size_t(hk) * size_t(pool.T) * 64U, pool.T, sm, ent);""")
    change(2213,2213,"""      lr::CpuEvents cpu_events;
      int active_bits = 0;
      for (int p = 0; p < pool.P; ++p) {
        const auto bit = h_act[size_t(h) * size_t(pool.P) + size_t(p)];
        if (bit > 1U) { active_bits = -2; break; }
        active_bits += int(bit);
      }""")
    change(2215,2215,"""        const uint64_t sk = (ho.active_pages >= 0 && ho.active_pages <= pool.P &&
                              ho.total_pages == pool.P) ? uint64_t(pool.P - ho.active_pages) : 0U;""")
    change(2218,2226,"""        if (ho.tier == 0U) ++f_s0;
        else if (ho.tier == 1U) ++f_s1;
        lr::real_head(reports, file_counts, int(fi), fname, rf, h, hk, deliv_fmt, ho,
                      current_poison[h], active_bits, cpu_events, false, nullptr);""")
    change(2240,2241,"""        cpu_events.fast_returned(b5_ok);
        if (!b5_ok) {
          cpu_events.start_refinement();""")
    change(2245,2245,"              cpu_events.produced_refinement();\n"+old[2244])
    change(2247,2247,"""              cpu_events.accepted_refinement();
              b5_ok = true;""")
    change(2252,2261,"""        lr::real_head(reports, file_counts, int(fi), fname, rf, h, hk, deliv_fmt, ho,
                      current_poison[h], active_bits, cpu_events, b5_ok, b5_z);""")
    change(2343,2364,r"""    const lr::FileStats file_stats{fname, rkv_sha, pool.T, pool.H_q, pool.H_kv, pool.P, used_B_seq,
      f_s0, f_s1, seal_ms, skip_pct, phys_skip_pct, f_mean_ent/double(pool.H_q), f_mean_sink/double(pool.H_q),
      dense_p50, v73_p50, speedup};
    files.push_back(file_stats.json(file_counts));
    std::printf("[%zu/%zu] %s %s\n", fi + 1, rkv_paths.size(), fname.c_str(), file_counts.json().c_str());""")
    change(2372,2390,r"""  const int status = lr::finish_real(out_json, prop.name, deliv_fmt, bench_batch_seqs,
                                     files, rkv_paths.size(), expected_heads, overall_skip,
                                     overall_phys_skip, reports);
  std::printf("V72.3 real report status=%d %s\n", status, reports.counts().json().c_str());
  return status;""")
    change(2726,2726,"""    else if (a == "--fmt") {
      if (i + 1 >= argc || !lr::format_argument(argv[++i], deliv_fmt)) return 2;
    }""")
    change(2730,2730,"""    else if (a == "--file" && i + 1 < argc) files.push_back(argv[++i]);
    else return 2;  // unknown or incomplete option""")
    new=list(old)
    for a,b,s in reversed(edits): new[a-1:b]=s.splitlines(keepends=True)
    data="".join(new).encode()
    patch="".join(difflib.unified_diff(old,new,"a/"+NAME,"b/"+NAME,n=4)).encode()
    write(root/NAME,data)
    write(root/"v72.3-reporting.patch",patch)
    # The complete patch includes all required new host files but no test main.
    complete=patch
    host_pins={}
    for name in HOST:
        dest="gpu_v72_3/"+name
        content=(Path(__file__).resolve().parents[1]/"src"/name).read_bytes()
        if not content.endswith(b"\n"): raise ValueError("host file newline")
        complete+="".join(difflib.unified_diff([],content.decode().splitlines(keepends=True),
                                                "/dev/null","b/"+dest,n=4)).encode()
        host_pins[dest]=sha(content)
    write(root/"v72.3-reporting-with-host.patch",complete)
    spans={}
    for name,a,b in (("device_and_kernel_code",52,1771),("launch_helpers",1835,1877),
                     ("fp64_fixtures",1880,1934),("bf16_fixtures",2022,2054),
                     ("cpu_comparator",1961,1979),("real_fast_call",2228,2239),
                     ("benchmark",2265,2342),("offload_body",2393,2711)):
        block="".join(old[a-1:b]).encode()
        if data.count(block)!=1: raise ValueError("immutable span "+name)
        spans[name]={"lines":[a,b],"sha256":sha(block)}
    for label in (b"exact_f64_head_ref",b"fp64_fa",b"fp64_cpu_match",b"bf16_sound_ok",
                  b"f_max_rel",b"err_sq",b"0.10 + 1e-12",b"++f_t2",b"++fp64_t3_esc"):
        if label in data: raise ValueError("old grade path remains "+str(label))
    receipt={"source_sha256":PIN,"patch_sha256":sha(patch),"patched_sha256":sha(data),
             "complete_patch_sha256":sha(complete),"added_host_sources":host_pins,
             "unchanged_ranges":spans,"changed_original_ranges":[[a,b] for a,b,s in edits],
             "compiled_cuda":False,"executed_cuda":False}
    write(root/"scope.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    return receipt

if __name__=="__main__":
    print(generate(*sys.argv[1:])["patched_sha256"])
