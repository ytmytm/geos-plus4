#!/bin/sh
# Keep autom4te locks off WSL network volumes without flock support.
exec autom4te --no-cache "$@"
