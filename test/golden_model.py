# SPDX-License-Identifier: Apache-2.0


def convolution_group(
    activations, weights, output_y, output_x, output_channel, activation_zero_point
):
    """Return four raw convolution sums in spatial-first, channel-second order."""
    height = len(activations)
    width = len(activations[0])
    input_channels = len(activations[0][0])
    output_channels = len(weights[0][0][0])
    sums = []

    # Reduce each logical output over the full kernel and all real input channels.
    for spatial_lane in range(2):
        for channel_lane in range(2):
            channel = output_channel + channel_lane
            if channel >= output_channels:
                sums.append(0)
                continue

            total = 0
            for kernel_y in range(3):
                for kernel_x in range(3):
                    image_y = output_y + kernel_y - 1
                    image_x = output_x + spatial_lane + kernel_x - 1
                    in_image = 0 <= image_y < height and 0 <= image_x < width
                    for input_channel in range(input_channels):
                        activation = activation_zero_point
                        if in_image:
                            activation = activations[image_y][image_x][input_channel]
                        weight = weights[kernel_y][kernel_x][input_channel][channel]
                        total += activation * weight
            sums.append(total)

    return tuple(sums)
