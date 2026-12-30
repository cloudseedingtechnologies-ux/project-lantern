#!/bin/bash
set -eu
for mod in gram exp9; do
 g++ -Wall -Wextra -Werror -std=c++17 -O3 -shared -fPIC "$mod.cpp" -o "$mod.so" -lgmpxx -lgmp
done
g++ -std=c++17 -O3 -march=haswell -Wall -Wextra -Werror -fPIC -shared exp9.cpp fast66.cpp -o palette3.so
g++ -std=c++17 -O3 -march=haswell -Wall -Wextra -Werror -fPIC -shared rans.cpp -o rans.so
g++ -Wall -Wextra -Werror -O3 -std=c++17 -ffp-contract=off -march=haswell -fPIC -shared native.cpp rans.cpp palette3.cpp -lgmpxx -lgmp -lz -o native.so
g++ -Wall -Wextra -Werror -O3 -std=c++17 -ffp-contract=off -march=haswell -fPIC -shared -DTAYLOR native.cpp rans.cpp palette3.cpp -lgmpxx -lgmp -lz -o taylor.so
g++ -Wall -Wextra -Werror -O3 -std=c++17 -ffp-contract=off -march=haswell -fPIC -shared dense_file.cpp -o dense.so
g++ -Wall -Wextra -Werror -O3 -std=c++17 -ffp-contract=off -march=haswell -fPIC -shared exact.cpp palette3.cpp -o exact.so
