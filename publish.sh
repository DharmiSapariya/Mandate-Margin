#!/usr/bin/env bash
# Publish the standalone idea pack to a private GitHub repository.
set -euo pipefail

fail() {
  printf '%s\n' "$*" >&2
  exit 1
}

if (( $# > 1 )); then fail "Usage: bash publish.sh [repository-name]"; fi
repo_name=${1:-KYA-Gateway}
[[ "$repo_name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ && ${#repo_name} -le 100 ]] || fail "Use a GitHub repository name without a path."
command -v git >/dev/null || fail "Install Git, then run this command again."
command -v gh >/dev/null || fail "Install GitHub CLI and sign in to github.com before publishing."

source_dir=$(cd -- "$(dirname -- "$0")" && pwd -P)
files=(README.md idea.html publish.sh assets/metered-homes.png assets/authorization.svg assets/confirmation-history.svg assets/artwork.txt)
[[ ! -L "$source_dir/assets" ]] || fail "The artwork must be a local directory inside the idea pack."
for file in "${files[@]}"; do
  [[ -f "$source_dir/$file" && ! -L "$source_dir/$file" ]] || fail "The idea pack is missing a regular file: $file"
done
marker='<!-- kya-gateway-idea: publish-v1 -->'
grep -Fqx "$marker" "$source_dir/README.md" || fail "This folder does not contain the KYA Gateway idea README."

export GH_HOST=github.com
export GH_PROMPT_DISABLED=1
gh auth status --hostname github.com >/dev/null 2>&1 || fail "Sign in once with gh auth login on github.com, then run the publish command again."
account=$(gh api --hostname github.com user --jq '[.login, (.id | tostring)] | join(" ")')
read -r owner user_id <<< "$account"
[[ -n "$owner" && "$user_id" =~ ^[0-9]+$ ]] || fail "GitHub did not return an account identity."
repository="$owner/$repo_name"

scratch=$(mktemp -d "${TMPDIR:-/tmp}/kya-idea.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
clone_dir="$scratch/checkout"

git_with_login() {
  git -c credential.helper= -c 'credential.https://github.com.helper=!gh auth git-credential' "$@"
}

if visibility=$(gh repo view "$repository" --json visibility --jq '.visibility' 2>/dev/null); then
  [[ "$visibility" == PRIVATE ]] || fail "The existing $repository repository is not private. Choose a different repository name."
else
  gh repo create "$repository" --private >/dev/null
fi

git_with_login clone --quiet "https://github.com/$repository.git" "$clone_dir"
if git -C "$clone_dir" rev-parse --verify HEAD >/dev/null 2>&1; then
  git -C "$clone_dir" show HEAD:README.md > "$scratch/previous-readme" 2>/dev/null || fail "The remote already contains a different project. Choose another repository name."
  grep -Fqx "$marker" "$scratch/previous-readme" || fail "The remote already contains a different project. Choose another repository name."
else
  git -C "$clone_dir" symbolic-ref HEAD refs/heads/main
fi

[[ ! -L "$clone_dir/assets" ]] || fail "The remote artwork directory must be a regular directory."
mkdir -p "$clone_dir/assets"
for file in "${files[@]}"; do
  [[ ! -L "$clone_dir/$file" ]] || fail "The remote path $file is a symbolic link. Publication stopped."
  [[ ! -d "$clone_dir/$file" ]] || fail "The remote path $file is a directory. Publication stopped."
  cp -- "$source_dir/$file" "$clone_dir/$file"
done
chmod +x "$clone_dir/publish.sh"
git -C "$clone_dir" add -- "${files[@]}"
if ! git -C "$clone_dir" diff --cached --quiet; then
  git -C "$clone_dir" -c "user.name=$owner" -c "user.email=$user_id+$owner@users.noreply.github.com" commit --quiet -m "Publish KYA Gateway idea guide"
  branch=$(git -C "$clone_dir" symbolic-ref --short HEAD)
  git_with_login -C "$clone_dir" push --quiet origin "HEAD:refs/heads/$branch"
fi
printf 'Private idea repository: https://github.com/%s\n' "$repository"
