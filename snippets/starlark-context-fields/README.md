# Starlark context fields

The same rule analyzes two targets. `inputs` collects two source files;
`bundle` depends on that one target and forwards its default files.

From this directory, run:

```sh
bazel build //:bundle
bazel cquery //:bundle --output=files
```

With Bazel 9.0.0, the second command prints these file paths (progress and
build-summary messages omitted):

```text
hello.txt
bye.txt
```

To inspect the direct dependency behind `bundle`'s `srcs` attribute:

```sh
bazel cquery 'labels(srcs, //:bundle)' --output=starlark '--starlark:expr=str(target.label)'
```

```text
@@//:inputs
```

`@@//:inputs` is the canonical label of the root module's `inputs` target.
While analyzing `bundle`, `ctx.attr.srcs` therefore contains one `Target`,
whereas `ctx.files.srcs` contains the two `File` artifacts published by that
target through `DefaultInfo.files`. This rule forwards existing artifacts;
it neither reads their contents nor registers an action.

Try removing `bye.txt` from the `inputs` target's `srcs` list in `BUILD.bazel`.
Predict which command's output changes, then run both queries again.
