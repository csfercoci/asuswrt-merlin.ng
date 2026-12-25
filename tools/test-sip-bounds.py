"""Exercise the actual bounded SIP parsers with a native C compiler."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / "release/src-rt-7.14.114.x/src/linux/linux-2.6.36/net/netfilter/nf_conntrack_sip.c").read_text()
start = source.index("static unsigned int sip_strtouint(")
end = source.index("/* skip ip address. returns its length. */", start)
harness = r"""
#include <assert.h>
#include <ctype.h>
#include <stdint.h>
#include <arpa/inet.h>
typedef uint16_t __be16;
#define SIP_PORT 5060
""" + source[start:end] + r"""
int main(void)
{
    const char digits[] = {'4', '2', '9', '4', '9', '6', '7', '2', '9', '5'};
    const char overflow[] = "4294967296 ";
    const char port_data[] = ":65535;";
    const char invalid[] = ":65536;";
    const char truncated[] = ":5060";
    const char *end, *p;
    __be16 port;
    assert(sip_strtouint(digits, digits + sizeof(digits), &end) == UINT32_MAX);
    assert(end == digits + sizeof(digits));
    assert(sip_strtouint(overflow, overflow + sizeof(overflow) - 1, &end) == 0);
    assert(end == overflow);
    p = port_data;
    assert(sip_parse_port(&p, port_data + sizeof(port_data) - 1, &port));
    assert(ntohs(port) == 65535 && *p == ';');
    p = invalid;
    assert(!sip_parse_port(&p, invalid + sizeof(invalid) - 1, &port));
    p = truncated;
    assert(!sip_parse_port(&p, truncated + sizeof(truncated) - 1, &port));
    p = port_data + 6;
    assert(sip_parse_port(&p, port_data + sizeof(port_data) - 1, &port));
    assert(ntohs(port) == SIP_PORT);
    return 0;
}
"""
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory)
    (path / "test.c").write_text(harness)
    subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                    str(path / "test.c"), "-o", str(path / "test")], check=True)
    subprocess.run([str(path / "test")], check=True)
print("SIP bounds tests passed")
