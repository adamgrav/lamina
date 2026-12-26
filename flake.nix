{
  description = "Lamina HTML reader study";
  inputs.nixpkgs.url = "https://channels.nixos.org/nixpkgs-unstable/nixexprs.tar.zst";
  outputs = { nixpkgs, ... }: {
    devShells = nixpkgs.lib.genAttrs [ "aarch64-darwin" "x86_64-linux" ] (system:
      let pkgs = import nixpkgs { inherit system; };
      in {
        default = pkgs.mkShellNoCC {
          packages = [ (import ./nix/blood.nix { inherit pkgs; }) pkgs.python3 ]
            ++ pkgs.lib.optionals pkgs.stdenv.hostPlatform.isLinux [ pkgs.clang pkgs.lld pkgs.libxml2 pkgs.time ];
          NIX_LDFLAGS = pkgs.lib.optionalString pkgs.stdenv.hostPlatform.isLinux
            "-rpath ${pkgs.lib.getLib pkgs.libxml2}/lib";
          BLOOD_CC = if pkgs.stdenv.hostPlatform.isDarwin then "/usr/bin/clang" else "clang";
          shellHook = "unset DEVELOPER_DIR SDKROOT";
        };
      });
  };
}
