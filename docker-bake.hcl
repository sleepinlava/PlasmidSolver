# docker buildx bake --load
variable "GHA_CACHE" {
  default = false
}

target "default" {
  matrix = {
    image = [
      { name = "runner",      tag = "plasmidsolver:local",                file = "Dockerfile",                       stage = "" },
      { name = "r-analysis",  tag = "plasmidsolver-r-analysis:latest",    file = "containers/Dockerfile.r-analysis", stage = "" },
      { name = "plasme",      tag = "plasmidsolver-plasme:1.1",           file = "containers/plasme/Dockerfile",     stage = "" },
      { name = "plasx",       tag = "plasmidsolver-plasx:latest",         file = "containers/Dockerfile.plasx",      stage = "plasx" },
      { name = "plasx-anvio", tag = "plasmidsolver-plasx-anvio:latest",   file = "containers/Dockerfile.plasx",      stage = "plasx-anvio" }
    ]
  }
  name       = image.name
  context    = "."
  dockerfile = image.file
  target     = image.stage
  tags       = [image.tag]
  platforms  = ["linux/amd64"]
  cache-from = GHA_CACHE ? ["type=gha,scope=plasmidsolver-${image.name}"] : []
  cache-to   = GHA_CACHE ? ["type=gha,mode=max,ignore-error=true,scope=plasmidsolver-${image.name}"] : []
}
