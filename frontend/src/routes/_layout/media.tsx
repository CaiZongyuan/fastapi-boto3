import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import { Image as ImageIcon, Upload } from "lucide-react"
import { useRef } from "react"

import { Button } from "@/components/ui/button"
import useCustomToast from "@/hooks/useCustomToast"
import { MediaService, type MediaVariant } from "@/lib/media"
import { handleError } from "@/utils"

export const Route = createFileRoute("/_layout/media")({
  component: Media,
  head: () => ({
    meta: [
      {
        title: "Media - FastAPI Cloud",
      },
    ],
  }),
})

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  const kb = bytes / 1024
  if (kb < 1024) return `${kb.toFixed(1)} KB`
  const mb = kb / 1024
  if (mb < 1024) return `${mb.toFixed(1)} MB`
  const gb = mb / 1024
  return `${gb.toFixed(2)} GB`
}

function useMediaUrl(id: string, variant: MediaVariant) {
  return useQuery({
    queryKey: ["media-url", id, variant],
    queryFn: () => MediaService.getImageUrl(id, variant),
    staleTime: 4 * 60 * 1000,
  })
}

function MediaThumb({ id }: { id: string }) {
  const { data, isLoading } = useMediaUrl(id, "thumb")
  if (isLoading) {
    return <div className="aspect-square rounded-md bg-muted" />
  }
  if (!data?.url) {
    return (
      <div className="aspect-square rounded-md bg-muted flex items-center justify-center text-muted-foreground">
        <ImageIcon className="h-6 w-6" />
      </div>
    )
  }
  return (
    <img
      src={data.url}
      className="aspect-square w-full rounded-md object-cover"
      alt="thumbnail"
      loading="lazy"
    />
  )
}

function Media() {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const { data: usage } = useQuery({
    queryKey: ["storage-usage-me"],
    queryFn: () => MediaService.getMyUsage(),
  })

  const { data: images } = useQuery({
    queryKey: ["media-images"],
    queryFn: () => MediaService.listImages(0, 60),
  })

  const uploadMutation = useMutation({
    mutationFn: (file: File) => MediaService.uploadImage(file),
    onSuccess: () => {
      showSuccessToast("Image uploaded")
      queryClient.invalidateQueries({ queryKey: ["media-images"] })
      queryClient.invalidateQueries({ queryKey: ["storage-usage-me"] })
      if (fileInputRef.current) fileInputRef.current.value = ""
    },
    onError: handleError.bind(showErrorToast),
  })

  const onPickFile = (file: File | null) => {
    if (!file) return
    uploadMutation.mutate(file)
  }

  const openNormal = async (id: string) => {
    try {
      const { url } = await MediaService.getImageUrl(id, "normal")
      window.open(url, "_blank", "noopener,noreferrer")
    } catch (e) {
      handleError.call(showErrorToast, e as any)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Media</h1>
          <p className="text-muted-foreground">
            Upload images and store them in S3-compatible storage.
          </p>
        </div>
        <div className="text-right text-sm text-muted-foreground">
          <div>Stored: {usage ? formatBytes(usage.bytes_stored) : "—"}</div>
          <div>Uploads: {usage ? usage.uploads_count : "—"}</div>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => onPickFile(e.target.files?.[0] ?? null)}
          disabled={uploadMutation.isPending}
        />
        <Button
          type="button"
          variant="secondary"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploadMutation.isPending}
        >
          <Upload className="mr-2 h-4 w-4" />
          Upload
        </Button>
      </div>

      {images?.data?.length ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
          {images.data.map((img) => (
            <button
              key={img.id}
              type="button"
              className="text-left"
              onClick={() => openNormal(img.id)}
            >
              <MediaThumb id={img.id} />
              <div className="mt-2 truncate text-xs text-muted-foreground">
                {img.original_filename || img.id}
              </div>
            </button>
          ))}
        </div>
      ) : (
        <div className="rounded-lg border p-10 text-center text-muted-foreground">
          No images yet. Upload your first one.
        </div>
      )}
    </div>
  )
}
