#include <Eigen/Dense>
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <string>
#include <vector>

using namespace Eigen;
using ScalarT = REAL;
constexpr int n = SIZE;
using Square = Matrix<ScalarT, n, n, RowMajor>;
using VectorT = Matrix<ScalarT, n, 1>;

static long long now() {
    timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) std::abort();
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

// One binary response: elapsed ns/call followed by the complete final result.
template<class Kernel>
void measure(int count, int length, Kernel kernel) {
    std::array<ScalarT, 256> out{};
    const auto start = now();
    for (int i = 0; i < count; ++i) {
        asm volatile("" ::: "memory");
        kernel(out.data());
        asm volatile("" : : "r"(out.data()) : "memory");
    }
    const auto elapsed = now() - start;
    double response[257] = {double(elapsed) / count};
    for (int i = 0; i < length; ++i) response[i+1] = out[i];
    if (std::fwrite(response, sizeof(double), length+1, stdout) != length+1) std::abort();
}

static void run(const std::string& op, int m, int count, ScalarT* a, ScalarT* b) {
    const Map<const Square> A(a);
    const Map<const Square> B(b);
    const Map<const VectorT> v(b);
#if GROUP == 1
    if (op == "gauss" || op == "lu") {
        measure(count, n, [&](auto out) { Map<VectorT>{out} = A.partialPivLu().solve(v); });
    } else if (op == "chol") {
        measure(count, n, [&](auto out) { Map<VectorT>{out} = A.llt().solve(v); });
    } else if (op == "lu_reuse") {
        const auto factor = A.partialPivLu();
        measure(count, n, [&](auto out) { Map<VectorT>{out} = factor.solve(v); });
    } else if (op == "chol_reuse") {
        const auto factor = A.llt();
        measure(count, n, [&](auto out) { Map<VectorT>{out} = factor.solve(v); });
    } else if (op == "matmul") {
        measure(count, n*n, [&](auto out) { Map<Square>{out}.noalias() = A * B; });
    } else if (op == "matvec") {
        measure(count, n, [&](auto out) { Map<VectorT>{out}.noalias() = A * v; });
    } else if (op == "outer") {
        measure(count, n*n, [&](auto out) { Map<Square>{out}.noalias() = A.col(0) * v.transpose(); });
    } else if (op == "frobenius") {
        measure(count, 1, [&](auto out) { out[0] = A.norm(); });
#if SIZE <= 4
    } else if (op == "inverse") {
        measure(count, n*n, [&](auto out) { Map<Square>{out} = A.inverse(); });
    } else if (op == "det") {
        measure(count, 1, [&](auto out) { out[0] = A.determinant(); });
#endif
    } else std::abort();
#elif GROUP == 2
    const bool vectors = op == "eigen";
    measure(count, vectors ? n+n*n : n, [&](auto out) {
        SelfAdjointEigenSolver<Square> solver(A, vectors ? ComputeEigenvectors : EigenvaluesOnly);
        if (solver.info() != Success) std::abort();
        Map<VectorT>{out} = solver.eigenvalues();
        if (vectors) Map<Square>{out+n} = solver.eigenvectors();
    });
#elif GROUP == 3
    constexpr int rows = n == 4 ? 4 : 8;
    using Design = Matrix<ScalarT, rows, n, RowMajor>;
    measure(count, n, [&](auto out) {
        JacobiSVD<Design> solver(Map<const Design>{a}, ComputeFullV);
        if (solver.info() != Success) std::abort();
        Map<VectorT>{out} = solver.matrixV().col(n-1);
    });
#elif GROUP == 4
    // Bounded dynamic rows keep Eigen's workspaces on the stack.
    using Design = Matrix<ScalarT, Dynamic, n, RowMajor, 225, n>;
    using RHS = Matrix<ScalarT, Dynamic, 3, RowMajor, 225, 3>;
    using Solution = Matrix<ScalarT, n, 3, RowMajor>;
    std::vector<ScalarT> buffers(count * m * (n+3));
    for (int i = 0; i < count; ++i) {
        auto ptr = buffers.data() + i*m*(n+3);
        std::copy_n(a, m*n, ptr);
        std::copy_n(b, m*3, ptr + m*n);
    }
    int index = 0;
    measure(count, 1+n*3, [&](auto out) {
        auto ptr = buffers.data() + index++ * m*(n+3);
        Map<Design> work(ptr, m, n);
        Map<const RHS> rhs(ptr + m*n, m, 3);
        VectorT scales = work.colwise().norm();
        for (int j=0; j<n; ++j)
            if (scales[j] != 0) work.col(j) /= scales[j];
        ColPivHouseholderQR<Design> qr(work);
        qr.setThreshold(std::max(m, n) * NumTraits<ScalarT>::epsilon());
        out[0] = qr.rank();
        if (out[0] == n) {
            Map<Solution> x(out+1);
            x = qr.solve(rhs);
            x.array().colwise() /= scales.array();
        }
    });
#endif
}

int main(int argc, char** argv) {
    if (argc != 5) return 2;
    const int m = std::atoi(argv[2]), count = std::atoi(argv[3]), samples = std::atoi(argv[4]);
    if (m < 1 || m > 225 || count < 1 || samples < 1) return 2;
    double raw[225*12];
    if (std::fread(raw, sizeof(double), 225*12, stdin) != 225*12) return 2;
    ScalarT data[225*12];
    std::copy(raw, raw + 225*12, data);
    for (int i=0; i<samples; ++i) run(argv[1], m, count, data, data+225*9);
}
