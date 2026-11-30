set -eu
cat /etc/apt/sources.list.d/alt.list
apt-cache show kernel-image-6.12 | head -50
printf '\nDEBUG PATHS\n'
for url in \
 https://ftp.altlinux.org/pub/distributions/ALTLinux/p11/branch/x86_64/debuginfo/ \
 https://ftp.altlinux.org/pub/distributions/ALTLinux/p11/branch/x86_64/RPMS.debuginfo/ \
 https://git.altlinux.org/tasks/408721/build/100/x86_64/rpms/; do
 echo "$url"
 curl -L -sS --max-time 20 "$url" | head -c 6000
done
